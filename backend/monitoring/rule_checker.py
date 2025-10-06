"""
Rule checker for exit conditions
Implements the hard rule: Close < 10EMA AND < 20EMA
"""

from typing import Dict, Tuple

class RuleChecker:
    """Checks exit rules for positions"""
    
    def __init__(self, exit_rules: Dict):
        """
        Initialize with recipe exit rules
        
        Args:
            exit_rules: exit_rules from recipe (JSONB)
        """
        self.exit_rules = exit_rules
        self.hard_rules = exit_rules.get('hard_rules', [])
    
    def check_dual_ema_break(
        self,
        close: float,
        ema10: float,
        ema20: float
    ) -> Tuple[str, Dict]:
        """
        Check the dual EMA break rule
        
        Rule: Exit if close < 10EMA AND close < 20EMA
        
        Args:
            close: Current close price
            ema10: 10-day EMA
            ema20: 20-day EMA
        
        Returns:
            (status, details) where status is HOLD or EXIT_RULE
        """
        # Check the rule
        below_ema10 = close < ema10
        below_ema20 = close < ema20
        
        if below_ema10 and below_ema20:
            status = 'EXIT_RULE'
        else:
            status = 'HOLD'
        
        # Calculate distances
        distance_to_ema10 = ((close - ema10) / ema10) * 100
        distance_to_ema20 = ((close - ema20) / ema20) * 100
        
        details = {
            'close': close,
            'ema10': ema10,
            'ema20': ema20,
            'below_ema10': below_ema10,
            'below_ema20': below_ema20,
            'distance_to_ema10_pct': round(distance_to_ema10, 2),
            'distance_to_ema20_pct': round(distance_to_ema20, 2)
        }
        
        return status, details
    
    def check_all_rules(
        self,
        close: float,
        ema10: float,
        ema20: float,
        dte: int,
        pivot: float = None
    ) -> Tuple[str, Dict]:
        """
        Check all rules (hard and soft)
        
        Args:
            close: Current close price
            ema10: 10-day EMA
            ema20: 20-day EMA
            dte: Days to expiration
            pivot: Original pivot level (optional)
        
        Returns:
            (status, details)
        """
        # Check hard rule (dual EMA break)
        status, details = self.check_dual_ema_break(close, ema10, ema20)
        
        # Check soft rules (warnings, not exits)
        warnings = []
        
        # DTE warning
        if dte <= 7:
            warnings.append({
                'type': 'dte_warning',
                'message': f'Option expires in {dte} days',
                'severity': 'high' if dte <= 3 else 'medium'
            })
        
        # False breakout caution
        if pivot and close < pivot:
            if close > ema10 or close > ema20:
                warnings.append({
                    'type': 'false_breakout',
                    'message': f'Price back below pivot (${pivot}) but still above one EMA',
                    'severity': 'medium'
                })
        
        details['warnings'] = warnings
        
        return status, details
