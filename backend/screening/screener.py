"""
Main screening engine
Orchestrates: Universe building → Pattern detection → Ranking → AI selection
"""

from typing import Dict, List, Optional
from datetime import date, datetime, timedelta
import pandas as pd

from data.polygon_client import get_polygon_client
from data.supabase_client import get_supabase_client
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
    
    def build_universe(self) -> List[str]:
        """
        Build universe of tickers to screen
        
        Returns:
            List of ticker symbols
        """
        universe_config = self.config['universe']
        
        # Get all tickers from Polygon.io
        print("Fetching ticker universe...")
        all_tickers = self.polygon.get_all_tickers(
            market='stocks',
            active=True,
            limit=5000
        )
        
        # Filter by market cap and volume
        market_cap_min = universe_config.get('market_cap_min', 5_000_000_000)
        volume_min = universe_config.get('volume_min', 2_000_000)
        
        filtered_tickers = []
        
        for ticker_data in all_tickers:
            ticker = ticker_data.get('ticker')
            market_cap = ticker_data.get('market_cap', 0)
            
            # Skip if market cap too low
            if market_cap < market_cap_min:
                continue
            
            # We'll check volume when we fetch OHLCV data
            filtered_tickers.append(ticker)
        
        print(f"Universe: {len(filtered_tickers)} tickers after market cap filter")
        
        return filtered_tickers
    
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
        # Fetch data
        df = self.fetch_and_prepare_data(ticker)
        if df is None:
            return None
        
        # Check volume requirement
        volume_min = self.config['universe'].get('volume_min', 2_000_000)
        recent_avg_volume = df.tail(20)['volume'].mean()
        
        if recent_avg_volume < volume_min:
            return None
        
        # Detect pattern
        pattern_found, pattern_data = self.pattern_detector.detect_full_pattern(df)
        
        if not pattern_found:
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
        
        # Screen each ticker
        print(f"Screening {len(universe)} tickers...")
        candidates = []
        
        for i, ticker in enumerate(universe):
            if (i + 1) % 50 == 0:
                print(f"Progress: {i + 1}/{len(universe)} tickers screened, {len(candidates)} candidates found")
            
            candidate = self.screen_ticker(ticker)
            if candidate:
                candidates.append(candidate)
        
        print(f"Screening complete: {len(candidates)} candidates found")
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
    
    def save_picks_to_database(self, picks: List[Dict], pick_date: date) -> List[Dict]:
        """
        Save Top 3 picks to database
        
        Args:
            picks: Top 3 picks from select_top_3
            pick_date: Date of screening
        
        Returns:
            Saved picks with IDs
        """
        picks_data = []
        
        for pick in picks:
            pick_data = {
                'recipe_id': self.recipe['id'],
                'ticker': pick['ticker'],
                'pick_date': pick_date.isoformat(),
                'rank': pick['rank'],
                'pivot_price': pick['pivot'],
                'current_price': pick['current_price'],
                'distance_to_pivot': pick['distance_to_pivot_pct'],
                'rationale': pick['rationale'],
                'risk_notes': pick['risks'],
                'metrics': {
                    'pattern_data': pick['pattern_data'],
                    'scores': pick['scores'],
                    'adr_pct': pick['adr_pct'],
                    'market_cap': pick['market_cap'],
                    'avg_volume': pick['avg_volume']
                },
                'status': 'active'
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
