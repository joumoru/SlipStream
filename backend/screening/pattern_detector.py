"""
Pattern detection for EMA Swing Breakout strategy
Detects: Big move → Consolidation with volume dry-up → Pivot
"""

import pandas as pd
from typing import Optional, Dict, List, Tuple
from datetime import date, timedelta

class PatternDetector:
    """Detects technical patterns for swing trading setups"""
    
    def __init__(self, config: Dict):
        """
        Initialize with recipe screening config
        
        Args:
            config: screening_config from recipe (JSONB)
        """
        self.config = config
        self.trend_req = config['trend_requirements']
        self.big_move = config['big_move_detection']
        self.consolidation = config['consolidation_detection']
        self.pivot_calc = config['pivot_calculation']
    
    def check_trend(self, df: pd.DataFrame) -> Tuple[bool, Dict]:
        """
        Check if ticker meets trend requirements (10EMA > 20EMA)
        
        Returns:
            (meets_criteria, metrics)
        """
        if df.empty or len(df) < 20:
            return False, {}
        
        latest = df.iloc[-1]
        ema10 = latest['ema10']
        ema20 = latest['ema20']
        close = latest['close']
        
        # Check 10EMA > 20EMA
        ema10_above_ema20 = ema10 > ema20
        
        # Calculate EMA slopes (% change over last 5 days)
        if len(df) >= 5:
            ema10_5_days_ago = df.iloc[-5]['ema10']
            ema20_5_days_ago = df.iloc[-5]['ema20']
            
            ema10_slope = ((ema10 - ema10_5_days_ago) / ema10_5_days_ago) * 100
            ema20_slope = ((ema20 - ema20_5_days_ago) / ema20_5_days_ago) * 100
        else:
            ema10_slope = 0
            ema20_slope = 0
        
        # Check price above 20EMA by minimum percentage
        price_above_ema20_pct = ((close - ema20) / ema20) * 100
        price_above_ema20_min = self.trend_req.get('price_above_ema20_min_pct', 2.0)
        
        # Evaluate criteria
        meets_criteria = (
            ema10_above_ema20 and
            ema10_slope >= self.trend_req.get('ema10_slope_min', 0.5) and
            ema20_slope >= self.trend_req.get('ema20_slope_min', 0.3) and
            price_above_ema20_pct >= price_above_ema20_min
        )
        
        metrics = {
            'ema10': float(ema10),
            'ema20': float(ema20),
            'ema10_above_ema20': ema10_above_ema20,
            'ema10_slope': round(ema10_slope, 2),
            'ema20_slope': round(ema20_slope, 2),
            'price_above_ema20_pct': round(price_above_ema20_pct, 2),
            'close': float(close)
        }
        
        return meets_criteria, metrics
    
    def detect_big_move(self, df: pd.DataFrame) -> Tuple[bool, Optional[Dict]]:
        """
        Detect big move RELATIVE TO STOCK'S VOLATILITY within lookback window
        
        Smart approach: A "big move" depends on the stock's typical range
        - AAPL (ADR ~2%): 4% move = 2x normal = BIG MOVE
        - Volatile stock (ADR ~8%): needs 12%+ move = 1.5x normal
        
        Formula: big_move_threshold = max(min_absolute_pct, adr * multiplier)
        
        Returns:
            (found, big_move_data) where big_move_data includes index, date, gain_pct
        """
        if df.empty:
            return False, None
        
        lookback_min = self.big_move.get('lookback_days_min', 3)
        lookback_max = self.big_move.get('lookback_days_max', 20)
        
        # Calculate stock's ADR (Average Daily Range)
        adr_pct = ((df['high'] - df['low']) / df['low'] * 100).tail(20).mean()
        
        # Big move = 1.8x the stock's typical daily range
        # But minimum of 3.5% to ensure it's actually significant
        adr_multiplier = self.big_move.get('adr_multiplier', 1.8)
        min_absolute_pct = self.big_move.get('min_absolute_pct', 3.5)
        min_gain_pct = max(min_absolute_pct, adr_pct * adr_multiplier)
        
        volume_confirmation = self.big_move.get('volume_confirmation', True)
        
        # Look for big move in the lookback window
        # We search from most recent backwards
        search_window = df.tail(lookback_max)
        
        for i in range(len(search_window) - 1, -1, -1):
            row = search_window.iloc[i]
            gain_pct = row['change_pct']
            
            # Check if this is a big move day
            if gain_pct >= min_gain_pct:
                # Optional: check volume confirmation
                if volume_confirmation and 'volume_avg_20' in row:
                    if pd.notna(row['volume_avg_20']) and row['volume'] < row['volume_avg_20']:
                        continue  # Skip if volume was below average
                
                # Calculate volume multiplier
                volume_mult = None
                if volume_confirmation and pd.notna(row.get('volume_avg_20')):
                    volume_mult = row['volume'] / row['volume_avg_20']
                
                # Found a big move!
                big_move_data = {
                    'index': search_window.index[i],
                    'date': row['date'] if 'date' in row else row.name,
                    'gain_pct': round(gain_pct, 2),
                    'high': float(row['high']),
                    'low': float(row['low']),
                    'close': float(row['close']),
                    'volume': int(row['volume']),
                    'volume_multiplier': round(volume_mult, 2) if volume_mult else None,
                    'days_ago': len(search_window) - i - 1,
                    'adr_pct': round(adr_pct, 2),
                    'threshold_used': round(min_gain_pct, 2)
                }
                
                return True, big_move_data
        
        return False, None
    
    def detect_consolidation(
        self,
        df: pd.DataFrame,
        big_move_data: Dict
    ) -> Tuple[bool, Optional[Dict]]:
        """
        Detect ACTIVE consolidation after big move with volume dry-up
        
        Important: Consolidation must extend to recent days (within last 2 days)
        to ensure we're catching stocks CURRENTLY in consolidation, not old patterns
        
        Args:
            df: Full DataFrame
            big_move_data: Data from detect_big_move
        
        Returns:
            (found, consolidation_data)
        """
        if df.empty or not big_move_data:
            return False, None
        
        big_move_idx = big_move_data['index']
        big_move_high = big_move_data['high']
        
        # Get data after big move
        big_move_position = df.index.get_loc(big_move_idx)
        after_big_move = df.iloc[big_move_position + 1:]
        
        if after_big_move.empty:
            return False, None
        
        duration_min = self.consolidation.get('duration_min_days', 3)
        duration_max = self.consolidation.get('duration_max_days', 15)
        must_stay_below_high = self.consolidation.get('must_stay_below_big_day_high', True)
        must_stay_above_ema20 = self.consolidation.get('must_stay_mostly_above_ema20', True)
        volume_dryup_required = self.consolidation.get('volume_dryup_required', True)
        volume_dryup_ratio_max = self.consolidation.get('volume_dryup_ratio_max', 0.85)
        
        # Try different consolidation lengths
        for cons_length in range(duration_min, min(duration_max + 1, len(after_big_move) + 1)):
            consolidation_df = after_big_move.iloc[:cons_length]
            
            if len(consolidation_df) < duration_min:
                continue
            
            # Check: stays below big move high
            if must_stay_below_high:
                if (consolidation_df['high'] > big_move_high).any():
                    continue  # Broke above, not a consolidation
            
            # Check: mostly above 20EMA (allow 1-2 days below)
            if must_stay_above_ema20:
                days_below_ema20 = (consolidation_df['close'] < consolidation_df['ema20']).sum()
                if days_below_ema20 > 2:
                    continue  # Too many days below EMA20
            
            # Check: volume dry-up
            if volume_dryup_required:
                # Get 10 days before big move for volume comparison
                pre_big_move_start = max(0, big_move_position - 10)
                pre_big_move_df = df.iloc[pre_big_move_start:big_move_position]
                
                if len(pre_big_move_df) < 5:
                    continue  # Not enough data
                
                median_vol_before = pre_big_move_df['volume'].median()
                median_vol_consolidation = consolidation_df['volume'].median()
                
                if median_vol_before == 0:
                    continue
                
                dryup_ratio = median_vol_consolidation / median_vol_before
                
                if dryup_ratio > volume_dryup_ratio_max:
                    continue  # Volume didn't dry up enough
            else:
                dryup_ratio = None
            
            # CRITICAL CHECK: Is consolidation CURRENT?
            # We want stocks that are IN consolidation NOW, not old patterns
            # Consolidation end must be within last 2 days of available data
            consolidation_end_position = big_move_position + cons_length
            last_bar_position = len(df) - 1
            days_since_consolidation_end = last_bar_position - consolidation_end_position
            
            if days_since_consolidation_end > 2:
                # Consolidation ended more than 2 days ago - might have already broken out
                # or broken down. Skip this old pattern.
                continue
            
            # Also check: hasn't broken out yet (current price still near/below pivot)
            current_price = float(df.iloc[-1]['close'])
            consolidation_high = float(consolidation_df['high'].max())
            
            # If price is >3% above consolidation high, likely already broke out
            if current_price > consolidation_high * 1.03:
                continue  # Already broken out - too late
            
            consolidation_low = float(consolidation_df['low'].min())
            
            consolidation_data = {
                'start_date': consolidation_df.iloc[0]['date'] if 'date' in consolidation_df.iloc[0] else consolidation_df.index[0],
                'end_date': consolidation_df.iloc[-1]['date'] if 'date' in consolidation_df.iloc[-1] else consolidation_df.index[-1],
                'duration_days': len(consolidation_df),
                'high': consolidation_high,
                'low': consolidation_low,
                'range_pct': round(((consolidation_high - consolidation_low) / consolidation_low) * 100, 2),
                'volume_dryup_ratio': round(dryup_ratio, 2) if dryup_ratio else None,
                'days_below_ema20': int(days_below_ema20) if must_stay_above_ema20 else None,
                'stayed_below_big_move_high': True,
                'days_since_end': days_since_consolidation_end,
                'is_current': days_since_consolidation_end <= 2
            }
            
            return True, consolidation_data
        
        return False, None
    
    def calculate_pivot(
        self,
        df: pd.DataFrame,
        consolidation_data: Dict
    ) -> float:
        """
        Calculate pivot level (breakout price to watch)
        
        Args:
            df: Full DataFrame
            consolidation_data: Data from detect_consolidation
        
        Returns:
            Pivot price
        """
        method = self.pivot_calc.get('method', 'consolidation_high')
        buffer_pct = self.pivot_calc.get('buffer_pct', 0.0)
        
        if method == 'consolidation_high':
            pivot = consolidation_data['high']
        else:
            # Default to consolidation high
            pivot = consolidation_data['high']
        
        # Apply buffer if specified
        if buffer_pct > 0:
            pivot = pivot * (1 + buffer_pct / 100)
        
        return round(pivot, 2)
    
    def detect_full_pattern(self, df: pd.DataFrame, debug: bool = False, ticker: str = "") -> Tuple[bool, Optional[Dict]]:
        """
        Detect complete pattern: Trend + Big Move + Consolidation
        
        Args:
            df: OHLCV dataframe with EMAs
            debug: If True, print detailed debugging info
            ticker: Ticker symbol (for debug messages)
        
        Returns:
            (found, pattern_data) with all metrics
        """
        # Step 1: Check trend
        trend_ok, trend_metrics = self.check_trend(df)
        if not trend_ok:
            if debug:
                print(f"  ✗ {ticker}: Trend failed - 10EMA: {trend_metrics.get('ema10_above_ema20')}, "
                      f"slope: {trend_metrics.get('ema10_slope', 0):.2f}%, "
                      f"price above 20EMA: {trend_metrics.get('price_above_ema20_pct', 0):.2f}%")
            return False, None
        
        # Step 2: Detect big move (relative to stock's ADR)
        big_move_found, big_move_data = self.detect_big_move(df)
        if not big_move_found:
            if debug:
                adr = ((df['high'] - df['low']) / df['low'] * 100).tail(20).mean()
                threshold = max(3.5, adr * 1.8)
                print(f"  ✗ {ticker}: No big move (ADR: {adr:.1f}%, need ≥{threshold:.1f}% day)")
            return False, None
        
        # Step 3: Detect consolidation after big move
        consolidation_found, consolidation_data = self.detect_consolidation(df, big_move_data)
        if not consolidation_found:
            if debug:
                # Get more info about why consolidation failed
                big_move_idx = big_move_data['index']
                days_since_move = len(df) - big_move_idx - 1
                if days_since_move < 3:
                    print(f"  ✗ {ticker}: Too soon after big move (only {days_since_move} days)")
                elif days_since_move > 15:
                    print(f"  ✗ {ticker}: Big move too old ({days_since_move} days ago)")
                else:
                    latest_price = float(df.iloc[-1]['close'])
                    consol_high = float(df.iloc[big_move_idx:]['high'].max())
                    if latest_price > consol_high * 1.03:
                        print(f"  ✗ {ticker}: Already broke out (${latest_price:.2f} > ${consol_high:.2f})")
                    else:
                        print(f"  ✗ {ticker}: Consolidation criteria not met (volume/range)")
            return False, None
        
        # Step 4: Calculate pivot
        pivot = self.calculate_pivot(df, consolidation_data)
        
        # Step 5: Calculate current distance to pivot
        current_price = float(df.iloc[-1]['close'])
        distance_to_pivot_pct = ((pivot - current_price) / current_price) * 100
        
        if debug:
            print(f"  ✓ {ticker}: Pattern found! Pivot: ${pivot:.2f}, "
                  f"Current: ${current_price:.2f}, Distance: {distance_to_pivot_pct:.2f}%")
        
        # Compile full pattern data
        pattern_data = {
            'trend': trend_metrics,
            'big_move': big_move_data,
            'consolidation': consolidation_data,
            'pivot': pivot,
            'current_price': current_price,
            'distance_to_pivot_pct': round(distance_to_pivot_pct, 2),
            'pattern_detected': True
        }
        
        return True, pattern_data
