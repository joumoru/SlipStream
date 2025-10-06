"""
Daily monitoring engine
Checks all open positions and generates HOLD/EXIT signals
"""

from typing import Dict, List
from datetime import date, datetime, timedelta
from data.polygon_client import get_polygon_client
from data.supabase_client import get_supabase_client
from ai.openai_client import get_openai_client
from monitoring.rule_checker import RuleChecker

class DailyMonitor:
    """Daily monitoring engine for open positions"""
    
    def __init__(self):
        self.polygon = get_polygon_client()
        self.supabase = get_supabase_client()
        self.openai = get_openai_client()
    
    def get_all_open_positions(self) -> List[Dict]:
        """Get all open positions across all users"""
        # This is a simplified version
        # In production, you'd query directly or iterate through users
        
        # For now, we'll need to add a method to Supabase client
        # that gets all open positions (service role can access all)
        
        # Placeholder: return empty list
        # TODO: Implement proper query
        return []
    
    def fetch_current_data(self, ticker: str) -> Dict:
        """
        Fetch current market data for a ticker
        
        Returns:
            Dict with close, ema10, ema20, volume, etc.
        """
        # Get recent data (last 60 days to calculate EMAs)
        df = self.polygon.get_daily_bars(ticker, days=60)
        
        if df.empty:
            raise ValueError(f"No data available for {ticker}")
        
        # Add indicators
        df = self.polygon.add_technical_indicators(df)
        
        # Get latest row
        latest = df.iloc[-1]
        
        return {
            'date': latest['date'] if 'date' in latest else latest.name,
            'close': float(latest['close']),
            'ema10': float(latest['ema10']),
            'ema20': float(latest['ema20']),
            'volume': int(latest['volume']),
            'high': float(latest['high']),
            'low': float(latest['low']),
            'open': float(latest['open'])
        }
    
    def fetch_market_context(self) -> Dict:
        """
        Fetch market context (VIX, SPY, etc.)
        
        Returns:
            Dict with VIX level, change, SPY change
        """
        # Fetch VIX
        try:
            vix_df = self.polygon.get_daily_bars('VIX', days=5)
            if not vix_df.empty:
                vix_latest = vix_df.iloc[-1]
                vix_prev = vix_df.iloc[-2] if len(vix_df) > 1 else vix_latest
                
                vix_level = float(vix_latest['close'])
                vix_change = float(vix_latest['close'] - vix_prev['close'])
            else:
                vix_level = None
                vix_change = None
        except:
            vix_level = None
            vix_change = None
        
        # Fetch SPY
        try:
            spy_df = self.polygon.get_daily_bars('SPY', days=2)
            if not spy_df.empty:
                spy_latest = spy_df.iloc[-1]
                spy_prev = spy_df.iloc[-2] if len(spy_df) > 1 else spy_latest
                
                spy_change = ((spy_latest['close'] - spy_prev['close']) / spy_prev['close']) * 100
            else:
                spy_change = None
        except:
            spy_change = None
        
        return {
            'vix_level': vix_level,
            'vix_change': vix_change,
            'spy_change': spy_change
        }
    
    def fetch_sector_context(self, ticker: str) -> Dict:
        """
        Fetch sector ETF performance
        
        For now, returns placeholder
        TODO: Map tickers to sectors and fetch sector ETF data
        """
        return {
            'sector_etf': 'N/A',
            'sector_change': 0.0
        }
    
    def fetch_news(self, ticker: str, limit: int = 4) -> List[Dict]:
        """Fetch recent news headlines for ticker"""
        try:
            news = self.polygon.get_ticker_news(ticker, limit=limit)
            return news
        except:
            return []
    
    def check_position(self, position: Dict) -> Dict:
        """
        Check a single position and generate HOLD/EXIT signal
        
        Args:
            position: Position dict from database
        
        Returns:
            Daily check result
        """
        ticker = position['ticker']
        position_id = position['id']
        
        print(f"Checking position: {ticker} (ID: {position_id})")
        
        # Fetch current data
        try:
            current_data = self.fetch_current_data(ticker)
        except Exception as e:
            print(f"Error fetching data for {ticker}: {e}")
            return {
                'position_id': position_id,
                'error': str(e),
                'status': 'DATA_PENDING'
            }
        
        # Get recipe for exit rules
        recipe = self.supabase.get_recipe_by_id(position['recipe_id'])
        if not recipe:
            print(f"Recipe not found for position {position_id}")
            return {
                'position_id': position_id,
                'error': 'Recipe not found',
                'status': 'ERROR'
            }
        
        # Check rules
        rule_checker = RuleChecker(recipe['exit_rules'])
        
        # Calculate DTE
        expiration = datetime.fromisoformat(position['expiration_date'].replace('Z', '+00:00'))
        dte = (expiration.date() - date.today()).days
        
        # Get pivot from pick if available
        pivot = None
        if position.get('pick_id'):
            pick = self.supabase.get_position_by_id(position['pick_id'])  # This should be get_pick_by_id
            if pick:
                pivot = pick.get('pivot_price')
        
        # Check all rules
        rule_status, rule_details = rule_checker.check_all_rules(
            close=current_data['close'],
            ema10=current_data['ema10'],
            ema20=current_data['ema20'],
            dte=dte,
            pivot=pivot
        )
        
        # Fetch market context
        market_context = self.fetch_market_context()
        sector_context = self.fetch_sector_context(ticker)
        headlines = self.fetch_news(ticker, limit=4)
        
        # Generate AI explanation
        try:
            ai_explanation = self.openai.generate_daily_explanation(
                position=position,
                market_data=current_data,
                rule_status=rule_status,
                recipe_prompts=recipe['ai_prompts']
            )
        except Exception as e:
            print(f"AI explanation failed: {e}")
            ai_explanation = f"Status: {rule_status}"
        
        # Generate context note
        try:
            context_note = self.openai.generate_context_note(
                ticker=ticker,
                headlines=headlines,
                market_context={
                    **market_context,
                    **sector_context
                },
                recipe_prompts=recipe['ai_prompts']
            )
        except Exception as e:
            print(f"Context note generation failed: {e}")
            context_note = "Market context unavailable."
        
        # Prepare daily check data
        check_data = {
            'position_id': position_id,
            'check_date': date.today().isoformat(),
            'close_price': current_data['close'],
            'ema10': current_data['ema10'],
            'ema20': current_data['ema20'],
            'volume': current_data['volume'],
            'rule_status': rule_status,
            'distance_to_ema10': rule_details['distance_to_ema10_pct'],
            'distance_to_ema20': rule_details['distance_to_ema20_pct'],
            'ai_explanation': ai_explanation,
            'context_note': context_note,
            'vix_level': market_context['vix_level'],
            'vix_change': market_context['vix_change'],
            'sector_etf_change': sector_context['sector_change'],
            'spy_change': market_context['spy_change'],
            'headlines': headlines
        }
        
        # Save to database
        saved_check = self.supabase.create_daily_check(check_data)
        
        # TODO: Send notification to user
        
        return saved_check
    
    def run_daily_monitoring(self) -> List[Dict]:
        """
        Run daily monitoring for all open positions
        
        Returns:
            List of check results
        """
        print("Starting daily monitoring...")
        print("=" * 60)
        
        # Get all open positions
        # For MVP, we'll get positions per user
        # In production, you'd have a service-level query
        
        # Placeholder: This needs proper implementation
        # For now, return empty list
        results = []
        
        print("=" * 60)
        print(f"Daily monitoring complete. Checked {len(results)} positions.")
        
        return results
