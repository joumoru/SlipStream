"""
Main screening engine
Orchestrates: Universe building → Pattern detection → Ranking → AI selection
"""

from typing import Dict, List, Optional
from datetime import date, datetime, timedelta
import pandas as pd
import time

from data.polygon_client import get_polygon_client
from data.supabase_client import get_supabase_client
from data.stock_universe import get_top_stocks_by_market_cap, get_already_screened_tickers
from ai.openai_client import get_openai_client
from screening.pattern_detector import PatternDetector
from screening.ranking import CandidateRanker


class Screener:
    """Main screening engine for finding Top-3 picks"""
    
    def __init__(self, recipe: Dict):
        """
        Initialize screener with recipe configuration
        
        Args:
            recipe: Full recipe object from database
        """
        self.recipe = recipe
        self.config = recipe['screening_config']
        self.polygon = get_polygon_client()
        self.supabase = get_supabase_client()
        self.openai = get_openai_client()
        
        self.pattern_detector = PatternDetector(self.config)
        self.ranker = CandidateRanker(self.config)
    
    def build_universe(self, batch_size: int = 25) -> List[str]:
        """
        Build universe of tickers to screen using intelligent batching
        
        PRODUCTION APPROACH (Rate-Limit Optimized):
        - Gets top 25 stocks by market cap per run
        - Tracks which stocks already screened this month
        - Automatically skips already-screened stocks
        - Orders by market cap descending (biggest/most liquid first)
        - Respects Polygon API rate limit (5 calls/min on basic plan)
        
        User Experience:
        - Run 1: Screens stocks #1-25 (AAPL, MSFT, NVDA...) → ~5 min
        - Run 2: Screens stocks #26-50 (skips #1-25) → ~5 min
        - Run 3: Screens stocks #51-75 → ~5 min
        - Etc...
        
        Benefits:
        - Fast: Only ~5 minutes per run
        - Smart: Never re-screens same stocks
        - Rate-limit friendly: Automatically paces API calls
        - Progressive: Each run adds more stocks to watchlist
        
        Args:
            batch_size: Number of stocks per batch (default 25)
        
        Returns:
            List of ticker symbols (next batch to screen)
        """
        print("\n" + "="*70)
        print("BUILDING SCREENING UNIVERSE (Smart Batching)")
        print("="*70)
        
        # Get tickers already screened this week
        current_week = date.today()
        already_screened = get_already_screened_tickers(
            recipe_id=self.recipe['id'],
            current_week=current_week
        )
        
        if already_screened:
            print(f"\n📊 Already screened this week: {len(already_screened)} stocks")
            print(f"   Will skip these and screen next {batch_size}")
        else:
            print(f"\n🆕 First screening run this week!")
            print(f"   Will screen top {batch_size} stocks by market cap")
        
        # Get next batch (automatically excludes already-screened)
        universe = get_top_stocks_by_market_cap(
            batch_size=batch_size,
            exclude_tickers=already_screened
        )
        
        print(f"\n✓ Universe ready: {len(universe)} stocks to screen")
        print(f"  Market cap rank: #{len(already_screened)+1} to #{len(already_screened)+len(universe)}")
        print(f"  Expected time: ~5-10 minutes")
        print("="*70 + "\n")
        
        return universe
    
    def get_earnings_calendar(self, month: int, year: int) -> List[str]:
        """
        Get tickers with earnings in specified month
        
        Note: Polygon.io doesn't have a dedicated earnings calendar endpoint in free/basic tiers.
        For MVP, we'll return empty list and add this later with a proper data source.
        
        Args:
            month: Month number (1-12)
            year: Year
        
        Returns:
            List of tickers with earnings this month
        """
        # TODO: Integrate earnings calendar API
        # Options:
        # 1. Polygon.io Premium (has earnings calendar)
        # 2. Alpha Vantage (has earnings calendar)
        # 3. Finnhub (has earnings calendar)
        # 4. Manual CSV/JSON file updated monthly
        
        print(f"Earnings calendar for {year}-{month:02d}: Not implemented yet (returning empty list)")
        return []
    
    def fetch_and_prepare_data(self, ticker: str, days: int = 60) -> Optional[pd.DataFrame]:
        """
        Fetch OHLCV data and add technical indicators
        
        Args:
            ticker: Stock ticker
            days: Number of days to fetch
        
        Returns:
            DataFrame with OHLCV + indicators, or None if error
        """
        try:
            df = self.polygon.get_daily_bars(ticker, days=days)
            
            if df.empty or len(df) < 30:
                return None
            
            # Add technical indicators
            df = self.polygon.add_technical_indicators(df)
            
            return df
        except Exception as e:
            print(f"Error fetching data for {ticker}: {e}")
            return None
    
    def screen_ticker(self, ticker: str) -> Optional[Dict]:
        """
        Screen a single ticker for the pattern
        
        Args:
            ticker: Stock ticker
        
        Returns:
            Candidate dict if pattern found, None otherwise
        """
        # Fetch data (last 60 days for 30-day pattern detection)
        df = self.fetch_and_prepare_data(ticker, days=60)
        if df is None:
            print(f"  ✗ {ticker}: Failed to fetch data")
            return None
        
        if len(df) < 30:
            print(f"  ✗ {ticker}: Insufficient data ({len(df)} days)")
            return None
        
        # Check volume requirement
        volume_min = self.config['universe'].get('volume_min', 2_000_000)
        recent_avg_volume = df.tail(20)['volume'].mean()
        
        if recent_avg_volume < volume_min:
            print(f"  ✗ {ticker}: Low volume ({recent_avg_volume:,.0f} < {volume_min:,.0f})")
            return None
        
        # Detect pattern (with debugging)
        pattern_found, pattern_data = self.pattern_detector.detect_full_pattern(df, debug=True, ticker=ticker)
        
        if not pattern_found:
            # Already printed debug info in pattern detector
            return None
        
        # Calculate ADR
        adr_pct = self.polygon.calculate_adr(df, period=20)
        
        # Get ticker details
        ticker_details = self.polygon.get_ticker_details(ticker)
        
        # Compile candidate
        candidate = {
            'ticker': ticker,
            'name': ticker_details.get('name', ticker) if ticker_details else ticker,
            'pattern_data': pattern_data,
            'adr_pct': round(adr_pct, 2),
            'sector_performance': 0.0,  # TODO: Calculate sector performance
            'market_cap': ticker_details.get('market_cap', 0) if ticker_details else 0,
            'avg_volume': int(recent_avg_volume),
            'screened_at': datetime.utcnow().isoformat()
        }
        
        return candidate
    
    def run_screening(
        self,
        universe: Optional[List[str]] = None,
        exclude_earnings: bool = True
    ) -> List[Dict]:
        """
        Run full screening process
        
        Args:
            universe: List of tickers to screen (if None, builds universe)
            exclude_earnings: Whether to exclude tickers with earnings this month
        
        Returns:
            List of candidates that meet criteria
        """
        # Build universe if not provided
        if universe is None:
            universe = self.build_universe()
        
        # Get earnings calendar for exclusion
        if exclude_earnings:
            today = date.today()
            earnings_tickers = self.get_earnings_calendar(today.month, today.year)
            print(f"Excluding {len(earnings_tickers)} tickers with earnings this month")
            universe = [t for t in universe if t not in earnings_tickers]
        
        # Screen each ticker with rate limiting
        print(f"Screening {len(universe)} tickers...")
        print(f"⚠️  Rate limit: 5 API calls/minute (Polygon basic plan)")
        print(f"   Expected time: ~{len(universe)//5 + 1} minutes\n")
        
        candidates = []
        screening_results = []  # Track all results (for history table)
        api_call_count = 0
        minute_start_time = time.time()
        
        for i, ticker in enumerate(universe):
            # Rate limiting: Max 5 calls per minute
            if api_call_count >= 5:
                elapsed = time.time() - minute_start_time
                if elapsed < 60:
                    wait_time = 60 - elapsed
                    print(f"  ⏳ Rate limit: waiting {wait_time:.0f}s...")
                    time.sleep(wait_time)
                # Reset counter
                api_call_count = 0
                minute_start_time = time.time()
            
            # Progress update
            if (i + 1) % 5 == 0:
                print(f"Progress: {i + 1}/{len(universe)} tickers screened, {len(candidates)} candidates found")
            
            candidate = self.screen_ticker(ticker)
            api_call_count += 1  # Each screen_ticker makes 1 API call
            
            if candidate:
                candidates.append(candidate)
                screening_results.append({'ticker': ticker, 'result': 'picked'})
                print(f"  ✓ {ticker}: Found pattern! Added to candidates")
            else:
                # Track rejection (reason was already printed in screen_ticker)
                screening_results.append({'ticker': ticker, 'result': 'rejected'})
        
        print(f"Screening complete: {len(candidates)} candidates found")
        
        # Save screening history (tracks ALL screened stocks)
        self.save_screening_history(screening_results)
        
        return candidates
    
    def select_top_3(self, candidates: List[Dict]) -> List[Dict]:
        """
        Use ranking + AI to select Top 3 picks
        
        Args:
            candidates: List of candidates from screening
        
        Returns:
            Top 3 picks with AI rationales
        """
        if not candidates:
            print("No candidates to rank")
            return []
        
        # Step 1: Rank candidates by composite score
        print(f"Ranking {len(candidates)} candidates...")
        ranked_candidates = self.ranker.rank_candidates(candidates, top_n=10)
        
        print(f"Top 10 candidates by score:")
        for i, c in enumerate(ranked_candidates[:10], 1):
            print(f"  {i}. {c['ticker']} - Score: {c['total_score']}")
        
        # Step 2: Prepare candidates for AI
        ai_candidates = []
        for c in ranked_candidates[:10]:
            ai_candidates.append({
                'ticker': c['ticker'],
                'name': c['name'],
                'pivot': c['pattern_data']['pivot'],
                'current_price': c['pattern_data']['current_price'],
                'distance_to_pivot_pct': c['pattern_data']['distance_to_pivot_pct'],
                'ema10': c['pattern_data']['trend']['ema10'],
                'ema20': c['pattern_data']['trend']['ema20'],
                'ema10_slope': c['pattern_data']['trend']['ema10_slope'],
                'ema20_slope': c['pattern_data']['trend']['ema20_slope'],
                'consolidation_duration': c['pattern_data']['consolidation']['duration_days'],
                'volume_dryup_ratio': c['pattern_data']['consolidation']['volume_dryup_ratio'],
                'adr_pct': c['adr_pct'],
                'total_score': c['total_score'],
                'scores': c['scores']
            })
        
        # Step 3: Get market context
        # TODO: Fetch real VIX, SPY, sector data
        market_context = {
            'vix_level': 'N/A (TODO)',
            'spy_trend': 'N/A (TODO)',
            'sector_summary': 'N/A (TODO)'
        }
        
        # Step 4: Use AI to select Top 3 with rationales
        print("Using AI to select Top 3 with rationales...")
        try:
            ai_picks = self.openai.rank_monthly_picks(
                candidates=ai_candidates,
                market_context=market_context,
                recipe_prompts=self.recipe['ai_prompts']
            )
            
            # Merge AI rationales with candidate data
            top_3 = []
            for ai_pick in ai_picks[:3]:
                # Find matching candidate
                ticker = ai_pick.get('ticker')
                candidate = next((c for c in ranked_candidates if c['ticker'] == ticker), None)
                
                if candidate:
                    top_3.append({
                        'ticker': ticker,
                        'rank': ai_pick.get('rank', len(top_3) + 1),
                        'name': candidate['name'],
                        'pivot': ai_pick.get('pivot', candidate['pattern_data']['pivot']),
                        'current_price': candidate['pattern_data']['current_price'],
                        'distance_to_pivot_pct': candidate['pattern_data']['distance_to_pivot_pct'],
                        'rationale': ai_pick.get('rationale', []),
                        'risks': ai_pick.get('risks', ''),
                        'pattern_data': candidate['pattern_data'],
                        'scores': candidate['scores'],
                        'adr_pct': candidate['adr_pct'],
                        'market_cap': candidate['market_cap'],
                        'avg_volume': candidate['avg_volume']
                    })
            
            return top_3
        
        except Exception as e:
            print(f"AI selection failed: {e}")
            print("Falling back to top 3 by score")
            
            # Fallback: just use top 3 by score
            top_3 = []
            for i, candidate in enumerate(ranked_candidates[:3], 1):
                top_3.append({
                    'ticker': candidate['ticker'],
                    'rank': i,
                    'name': candidate['name'],
                    'pivot': candidate['pattern_data']['pivot'],
                    'current_price': candidate['pattern_data']['current_price'],
                    'distance_to_pivot_pct': candidate['pattern_data']['distance_to_pivot_pct'],
                    'rationale': [
                        f"Strong trend: 10EMA > 20EMA with {candidate['pattern_data']['trend']['ema10_slope']}% slope",
                        f"Clean consolidation: {candidate['pattern_data']['consolidation']['duration_days']} days with volume dry-up",
                        f"Pivot at ${candidate['pattern_data']['pivot']}, {abs(candidate['pattern_data']['distance_to_pivot_pct'])}% away"
                    ],
                    'risks': 'Market conditions may change; watch volume on breakout',
                    'pattern_data': candidate['pattern_data'],
                    'scores': candidate['scores'],
                    'adr_pct': candidate['adr_pct'],
                    'market_cap': candidate['market_cap'],
                    'avg_volume': candidate['avg_volume']
                })
            
            return top_3
    
    def save_screening_history(self, screening_results: List[Dict]) -> None:
        """
        Save screening history for all checked stocks (picked + rejected)
        This prevents re-screening the same stocks in subsequent runs
        
        Auto-cleanup: Old weeks are deleted automatically (keeps current week only)
        Perfect for swing trading - fresh start each week!
        
        Args:
            screening_results: List of {'ticker': str, 'result': 'picked'|'rejected'}
        """
        if not screening_results:
            return
        
        # Get Monday of current week (ISO week starts Monday)
        today = date.today()
        days_since_monday = today.weekday()  # Monday = 0, Sunday = 6
        current_week_start = today - timedelta(days=days_since_monday)
        
        try:
            # Step 1: Clean up old history (previous weeks)
            # This ensures we only keep current week's data
            self.supabase.client.table('screening_history').delete().lt(
                'screening_week', current_week_start.isoformat()
            ).execute()
            
            # Step 2: Save new screening results
            history_records = []
            for result in screening_results:
                record = {
                    'recipe_id': self.recipe['id'],
                    'ticker': result['ticker'],
                    'screening_week': current_week_start.isoformat(),
                    'result': result['result']
                }
                history_records.append(record)
            
            # Bulk insert (ignore duplicates due to unique constraint)
            self.supabase.client.table('screening_history').insert(
                history_records
            ).execute()
            
            week_range = f"{current_week_start.strftime('%b %d')} - {(current_week_start + timedelta(days=6)).strftime('%b %d')}"
            print(f"\n✓ Saved screening history: {len(history_records)} stocks tracked (week of {week_range})")
        except Exception as e:
            # Table might not exist yet
            if 'screening_history' in str(e).lower() and 'does not exist' in str(e).lower():
                print(f"\n⚠️  Warning: screening_history table not found")
                print(f"   Run ADD_SCREENING_HISTORY_TABLE.sql in Supabase to enable progressive screening")
            else:
                print(f"\n⚠️  Warning: Could not save screening history: {e}")
    
    def save_picks_to_database(self, picks: List[Dict], pick_date: date) -> List[Dict]:
        """
        Save Top 3 picks to database
        
        Args:
            picks: Top 3 picks from select_top_3
            pick_date: Date of screening
        
        Returns:
            Saved picks with IDs
        """
        import json
        import numpy as np
        
        def convert_to_json_serializable(obj):
            """Convert numpy/pandas types to native Python types for JSON serialization"""
            from datetime import date, datetime
            
            if isinstance(obj, (np.integer, np.int64, np.int32)):
                return int(obj)
            elif isinstance(obj, (np.floating, np.float64, np.float32)):
                return float(obj)
            elif isinstance(obj, (np.bool_, bool)):
                return bool(obj)
            elif isinstance(obj, (date, datetime)):
                return obj.isoformat()
            elif isinstance(obj, dict):
                return {k: convert_to_json_serializable(v) for k, v in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [convert_to_json_serializable(item) for item in obj]
            else:
                return obj
        
        picks_data = []
        
        for pick in picks:
            # Convert all data to JSON-serializable types
            pick_data = {
                'recipe_id': self.recipe['id'],
                'ticker': pick['ticker'],
                'pick_date': pick_date.isoformat(),
                'rank': int(pick['rank']),
                'pivot_price': float(pick['pivot']),
                'current_price': float(pick['current_price']),
                'distance_to_pivot': float(pick['distance_to_pivot_pct']),
                'rationale': pick['rationale'],
                'risk_notes': pick['risks'],
                'metrics': convert_to_json_serializable({
                    'pattern_data': pick['pattern_data'],
                    'scores': pick['scores'],
                    'adr_pct': pick['adr_pct'],
                    'market_cap': pick['market_cap'],
                    'avg_volume': pick['avg_volume']
                }),
                'status': 'monitoring',  # Start in monitoring status, wait for breakout
                'status_notes': 'In consolidation - monitoring for high volume breakout'
            }
            picks_data.append(pick_data)
        
        # Save to database
        saved_picks = self.supabase.create_picks(picks_data)
        
        print(f"Saved {len(saved_picks)} picks to database")
        return saved_picks
    
    def run_monthly_screening(self) -> List[Dict]:
        """
        Run complete monthly screening process
        
        Returns:
            Top 3 picks (saved to database)
        """
        print(f"Starting monthly screening for recipe: {self.recipe['name']}")
        print("=" * 60)
        
        # Run screening
        candidates = self.run_screening()
        
        if not candidates:
            print("No candidates found!")
            return []
        
        # Select Top 3
        top_3 = self.select_top_3(candidates)
        
        if not top_3:
            print("Failed to select Top 3!")
            return []
        
        # Save to database
        pick_date = date.today()
        saved_picks = self.save_picks_to_database(top_3, pick_date)
        
        print("=" * 60)
        print(f"Monthly screening complete! Top 3 picks:")
        for pick in saved_picks:
            print(f"  {pick['rank']}. {pick['ticker']} - Pivot: ${pick['pivot_price']}")
        
        return saved_picks
