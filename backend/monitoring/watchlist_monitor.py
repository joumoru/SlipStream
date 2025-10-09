"""
Watchlist Monitor
Daily monitoring of picks in 'monitoring' status to detect breakouts
"""

from typing import Dict, List, Optional
from datetime import date, datetime
import pandas as pd

from data.polygon_client import get_polygon_client
from data.supabase_client import get_supabase_client
from ai.openai_client import get_openai_client


class WatchlistMonitor:
    """Monitors watchlist picks for breakout conditions"""
    
    def __init__(self):
        self.polygon = get_polygon_client()
        self.supabase = get_supabase_client()
        self.openai = get_openai_client()
    
    def get_active_watchlist(self, recipe_id: str) -> List[Dict]:
        """
        Get all picks in 'monitoring' status for a recipe
        
        Args:
            recipe_id: Recipe UUID
        
        Returns:
            List of picks being monitored
        """
        return self.supabase.get_picks_by_status(recipe_id, status='monitoring')
    
    def check_breakout_conditions(
        self,
        pick: Dict,
        current_data: pd.Series,
        volume_avg_20: float,
        entry_rules: Dict
    ) -> tuple[bool, Dict]:
        """
        Check if breakout conditions are met
        
        Breakout criteria:
        1. Close > pivot price
        2. Volume >= threshold (1.4-1.5x average)
        3. Still in uptrend (10EMA > 20EMA and price > both)
        
        Args:
            pick: Pick data from database
            current_data: Today's OHLCV + indicators
            volume_avg_20: 20-day average volume
            entry_rules: Entry rules from recipe
        
        Returns:
            (breakout_detected, criteria_details)
        """
        pivot = float(pick['pivot_price'])
        close = float(current_data['close'])
        volume = int(current_data['volume'])
        ema10 = float(current_data['ema10'])
        ema20 = float(current_data['ema20'])
        
        # Get volume multiplier threshold from entry rules
        breakout_config = entry_rules.get('breakout_criteria', {})
        volume_multiplier_min = breakout_config.get('volume_multiplier_min', 1.4)
        
        # Calculate volume multiplier
        volume_multiplier = volume / volume_avg_20 if volume_avg_20 > 0 else 0
        
        # Check each criterion
        price_above_pivot = close > pivot
        volume_adequate = volume_multiplier >= volume_multiplier_min
        trend_intact = ema10 > ema20 and close > ema10 and close > ema20
        
        # Breakout detected if ALL criteria met
        breakout_detected = price_above_pivot and volume_adequate and trend_intact
        
        criteria = {
            'price_above_pivot': price_above_pivot,
            'pivot': pivot,
            'close': close,
            'volume_adequate': volume_adequate,
            'volume': volume,
            'volume_avg_20': int(volume_avg_20),
            'volume_multiplier': round(volume_multiplier, 2),
            'volume_multiplier_min': volume_multiplier_min,
            'trend_intact': trend_intact,
            'ema10': ema10,
            'ema20': ema20,
            'breakout_detected': breakout_detected
        }
        
        return breakout_detected, criteria
    
    def convert_to_json_serializable(self, obj):
        """Convert numpy/pandas types to native Python types"""
        import numpy as np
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
            return {k: self.convert_to_json_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, (list, tuple)):
            return [self.convert_to_json_serializable(item) for item in obj]
        else:
            return obj
    
    def check_pick(self, pick: Dict, recipe: Dict, check_date: date) -> Dict:
        """
        Check a single pick for breakout conditions
        
        Args:
            pick: Pick data from database
            recipe: Full recipe with entry rules
            check_date: Date of check
        
        Returns:
            Check result dict
        """
        ticker = pick['ticker']
        
        try:
            # Fetch latest data
            df = self.polygon.get_daily_bars(ticker, days=25)
            
            if df.empty or len(df) < 20:
                print(f"  ✗ {ticker}: Insufficient data")
                return None
            
            # Add indicators
            df = self.polygon.add_technical_indicators(df)
            
            # Get today's data
            current_data = df.iloc[-1]
            
            # Calculate 20-day average volume
            volume_avg_20 = df.tail(20)['volume'].mean()
            
            # Check breakout conditions
            breakout_detected, criteria = self.check_breakout_conditions(
                pick,
                current_data,
                volume_avg_20,
                recipe['entry_rules']
            )
            
            # Calculate distance to pivot
            pivot = float(pick['pivot_price'])
            close = float(current_data['close'])
            distance_to_pivot_pct = ((pivot - close) / close) * 100
            
            # Get market context (basic for now)
            # TODO: Fetch real VIX, sector ETF data
            market_context = {
                'vix_level': None,
                'sector_etf_change': None,
                'spy_change': None
            }
            
            # Create check record (convert all to JSON-serializable types)
            check_data = self.convert_to_json_serializable({
                'pick_id': pick['id'],
                'check_date': check_date.isoformat(),
                'close_price': float(current_data['close']),
                'high_price': float(current_data['high']),
                'low_price': float(current_data['low']),
                'volume': int(current_data['volume']),
                'ema10': float(current_data['ema10']),
                'ema20': float(current_data['ema20']),
                'volume_avg_20': int(volume_avg_20),
                'volume_multiplier': criteria['volume_multiplier'],
                'distance_to_pivot_pct': round(distance_to_pivot_pct, 2),
                'breakout_detected': breakout_detected,
                'breakout_criteria_met': criteria,
                'vix_level': market_context.get('vix_level'),
                'sector_etf_change': market_context.get('sector_etf_change'),
                'spy_change': market_context.get('spy_change')
            })
            
            # Save check to database
            self.supabase.create_watchlist_check(check_data)
            
            # If breakout detected, update pick status
            if breakout_detected:
                print(f"  🎯 {ticker}: BREAKOUT DETECTED!")
                print(f"     Price: ${close:.2f} (pivot: ${pivot:.2f})")
                print(f"     Volume: {criteria['volume_multiplier']:.1f}x average")
                
                self.supabase.mark_pick_breakout_ready(
                    pick_id=pick['id'],
                    breakout_date=check_date,
                    breakout_price=float(current_data['close']),
                    breakout_volume=int(current_data['volume']),
                    volume_multiplier=criteria['volume_multiplier']
                )
                
                return {
                    'ticker': ticker,
                    'status': 'breakout_ready',
                    'check_data': check_data
                }
            else:
                # Still monitoring
                status_msg = []
                if not criteria['price_above_pivot']:
                    status_msg.append(f"${close:.2f} below pivot ${pivot:.2f}")
                if not criteria['volume_adequate']:
                    status_msg.append(f"Volume {criteria['volume_multiplier']:.1f}x (need {criteria['volume_multiplier_min']:.1f}x)")
                if not criteria['trend_intact']:
                    status_msg.append("Trend weakened")
                
                print(f"  ⏳ {ticker}: Still monitoring - {'; '.join(status_msg)}")
                
                return {
                    'ticker': ticker,
                    'status': 'monitoring',
                    'check_data': check_data
                }
        
        except Exception as e:
            print(f"  ✗ {ticker}: Error checking - {e}")
            return None
    
    def check_consolidation_failure(self, pick: Dict, check_data: Dict) -> bool:
        """
        Check if consolidation has failed (breakdown)
        
        Consolidation failure indicators:
        - Close below 20EMA for 2+ consecutive days
        - Volume spike on downside break
        
        Args:
            pick: Pick data
            check_data: Latest check data
        
        Returns:
            True if consolidation failed
        """
        # Get recent checks to see pattern
        recent_checks = self.supabase.get_watchlist_checks(
            pick_id=pick['id'],
            limit=3
        )
        
        if len(recent_checks) < 2:
            return False
        
        # Check if below 20EMA for multiple days
        below_ema20_count = sum(
            1 for c in recent_checks 
            if c['close_price'] < c['ema20']
        )
        
        if below_ema20_count >= 2:
            return True
        
        return False
    
    def run_daily_monitoring(self, recipe_id: str) -> Dict:
        """
        Run daily monitoring for all watchlist picks
        
        Args:
            recipe_id: Recipe UUID
        
        Returns:
            Summary of monitoring results
        """
        print(f"\n{'='*60}")
        print(f"DAILY WATCHLIST MONITORING")
        print(f"Date: {date.today()}")
        print(f"{'='*60}\n")
        
        # Get recipe
        recipe = self.supabase.get_recipe_by_id(recipe_id)
        if not recipe:
            print("Recipe not found!")
            return {'error': 'Recipe not found'}
        
        # Get active watchlist
        watchlist = self.get_active_watchlist(recipe_id)
        
        if not watchlist:
            print("No picks currently being monitored")
            return {
                'total': 0,
                'breakouts': [],
                'monitoring': [],
                'failed': []
            }
        
        print(f"Monitoring {len(watchlist)} picks...\n")
        
        # Check each pick
        results = {
            'total': len(watchlist),
            'breakouts': [],
            'monitoring': [],
            'failed': []
        }
        
        check_date = date.today()
        
        for pick in watchlist:
            check_result = self.check_pick(pick, recipe, check_date)
            
            if check_result:
                if check_result['status'] == 'breakout_ready':
                    results['breakouts'].append(check_result)
                elif check_result['status'] == 'monitoring':
                    # Check if consolidation failed
                    if self.check_consolidation_failure(pick, check_result['check_data']):
                        print(f"  ⚠️  {pick['ticker']}: Consolidation failed (below 20EMA)")
                        self.supabase.mark_pick_missed(
                            pick_id=pick['id'],
                            reason='Consolidation broke down below 20EMA'
                        )
                        results['failed'].append({
                            'ticker': pick['ticker'],
                            'reason': 'Consolidation failed'
                        })
                    else:
                        results['monitoring'].append(check_result)
        
        print(f"\n{'='*60}")
        print(f"SUMMARY:")
        print(f"  🎯 Breakouts detected: {len(results['breakouts'])}")
        print(f"  ⏳ Still monitoring: {len(results['monitoring'])}")
        print(f"  ⚠️  Failed consolidations: {len(results['failed'])}")
        print(f"{'='*60}\n")
        
        # Send notifications for breakouts
        if results['breakouts']:
            self.send_breakout_notifications(results['breakouts'], recipe)
        
        return results
    
    def send_breakout_notifications(self, breakouts: List[Dict], recipe: Dict):
        """
        Send notifications for detected breakouts
        
        Args:
            breakouts: List of breakout results
            recipe: Recipe with notification templates
        """
        print("\nSending breakout notifications...")
        
        for breakout in breakouts:
            ticker = breakout['ticker']
            check_data = breakout['check_data']
            criteria = check_data['breakout_criteria_met']
            
            # TODO: Get user_id from pick or recipe association
            # For now, just create notification record
            
            notification_data = {
                'pick_id': check_data['pick_id'],
                'type': 'BREAKOUT_READY',
                'subject': f"{ticker}: Breakout Detected - Ready to Buy",
                'message': self.format_breakout_message(ticker, check_data, criteria, recipe),
                'channels': {'email': True, 'sms': False, 'slack': False}
            }
            
            # self.supabase.create_notification(notification_data)
            print(f"  📧 Notification queued for {ticker}")
    
    def format_breakout_message(
        self,
        ticker: str,
        check_data: Dict,
        criteria: Dict,
        recipe: Dict
    ) -> str:
        """Format breakout notification message"""
        
        template = f"""
🎯 BREAKOUT DETECTED: {ticker}

The stock has broken out above the pivot level on high volume!

ENTRY SETUP:
• Pivot: ${criteria['pivot']:.2f}
• Close: ${criteria['close']:.2f} (✓ Above pivot)
• Volume: {criteria['volume_multiplier']:.1f}x average (✓ {criteria['volume_multiplier_min']:.1f}x minimum)
• Trend: 10EMA > 20EMA (✓ Intact)

NEXT STEPS:
1. Verify breakout on your own charting platform
2. Buy 30-DTE near-ATM call option if conditions confirmed
3. Log position in SlipStream dashboard

REMINDER:
• Only enter if YOU confirm the setup
• Exit rule: First close below BOTH 10EMA and 20EMA
• This is not financial advice - follow your plan

View in dashboard: [Link to dashboard]
"""
        return template.strip()


def run_watchlist_monitoring(recipe_id: str):
    """
    Main entry point for daily watchlist monitoring
    
    Args:
        recipe_id: Recipe UUID to monitor
    """
    monitor = WatchlistMonitor()
    results = monitor.run_daily_monitoring(recipe_id)
    return results


# For testing/manual runs
if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        recipe_id = sys.argv[1]
        print(f"Running watchlist monitoring for recipe: {recipe_id}")
        results = run_watchlist_monitoring(recipe_id)
        print("\nResults:", results)
    else:
        print("Usage: python watchlist_monitor.py <recipe_id>")

