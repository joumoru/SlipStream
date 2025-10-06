"""
Ranking algorithm for screening candidates
Scores based on: proximity, trend quality, consolidation quality, volatility fit, sector tailwind
"""

from typing import Dict, List
import pandas as pd

class CandidateRanker:
    """Ranks screening candidates based on multiple factors"""
    
    def __init__(self, config: Dict):
        """
        Initialize with recipe screening config
        
        Args:
            config: screening_config from recipe (JSONB)
        """
        self.config = config
        self.volatility_fit = config.get('volatility_fit', {})
    
    def score_proximity_to_pivot(self, distance_pct: float) -> float:
        """
        Score based on proximity to pivot (0-30 points)
        
        Sweet spot: 0-2% below pivot
        
        Args:
            distance_pct: Percentage distance to pivot (negative if above, positive if below)
        
        Returns:
            Score (0-30)
        """
        abs_distance = abs(distance_pct)
        
        if distance_pct < 0:
            # Already above pivot (late)
            return 5.0
        elif distance_pct <= 2.0:
            # Sweet spot: 0-2% below
            return 30.0
        elif distance_pct <= 5.0:
            # Acceptable: 2-5% below
            return 20.0
        else:
            # Too far: >5% below
            return 10.0
    
    def score_trend_quality(self, trend_metrics: Dict) -> float:
        """
        Score based on trend quality (0-25 points)
        
        Factors:
        - EMA slopes (steeper is better)
        - Distance above 20EMA (cushion)
        
        Args:
            trend_metrics: Trend data from pattern detector
        
        Returns:
            Score (0-25)
        """
        score = 0.0
        
        # EMA10 slope (0-10 points)
        ema10_slope = trend_metrics.get('ema10_slope', 0)
        if ema10_slope >= 2.0:
            score += 10.0
        elif ema10_slope >= 1.0:
            score += 7.0
        elif ema10_slope >= 0.5:
            score += 4.0
        
        # EMA20 slope (0-8 points)
        ema20_slope = trend_metrics.get('ema20_slope', 0)
        if ema20_slope >= 1.5:
            score += 8.0
        elif ema20_slope >= 0.8:
            score += 5.0
        elif ema20_slope >= 0.3:
            score += 3.0
        
        # Price above 20EMA (0-7 points)
        price_above_ema20 = trend_metrics.get('price_above_ema20_pct', 0)
        if price_above_ema20 >= 5.0:
            score += 7.0
        elif price_above_ema20 >= 3.0:
            score += 5.0
        elif price_above_ema20 >= 2.0:
            score += 3.0
        
        return min(score, 25.0)
    
    def score_consolidation_quality(self, consolidation_data: Dict) -> float:
        """
        Score based on consolidation quality (0-20 points)
        
        Factors:
        - Duration (5-10 days optimal)
        - Volume dry-up ratio (lower is better)
        - Tightness (smaller range is better)
        
        Args:
            consolidation_data: Consolidation data from pattern detector
        
        Returns:
            Score (0-20)
        """
        score = 0.0
        
        # Duration (0-7 points) - bell curve, 5-10 days optimal
        duration = consolidation_data.get('duration_days', 0)
        if 5 <= duration <= 10:
            score += 7.0
        elif 3 <= duration <= 12:
            score += 5.0
        else:
            score += 2.0
        
        # Volume dry-up (0-8 points) - lower ratio is better
        dryup_ratio = consolidation_data.get('volume_dryup_ratio')
        if dryup_ratio is not None:
            if dryup_ratio <= 0.6:
                score += 8.0
            elif dryup_ratio <= 0.75:
                score += 6.0
            elif dryup_ratio <= 0.85:
                score += 4.0
            else:
                score += 2.0
        
        # Tightness (0-5 points) - smaller range is better
        range_pct = consolidation_data.get('range_pct', 100)
        if range_pct <= 3.0:
            score += 5.0
        elif range_pct <= 5.0:
            score += 4.0
        elif range_pct <= 8.0:
            score += 3.0
        else:
            score += 1.0
        
        return min(score, 20.0)
    
    def score_volatility_fit(self, adr_pct: float) -> float:
        """
        Score based on volatility fit (0-15 points)
        
        Ideal ADR: ~6-7%
        Acceptable: 5-8%
        
        Args:
            adr_pct: Average Daily Range percentage
        
        Returns:
            Score (0-15)
        """
        adr_min = self.volatility_fit.get('adr_min_pct', 5.0)
        adr_max = self.volatility_fit.get('adr_max_pct', 8.0)
        adr_ideal = self.volatility_fit.get('adr_ideal_pct', 6.5)
        
        if adr_min <= adr_pct <= adr_max:
            # Within acceptable range
            # Score higher if closer to ideal
            distance_from_ideal = abs(adr_pct - adr_ideal)
            if distance_from_ideal <= 0.5:
                return 15.0
            elif distance_from_ideal <= 1.0:
                return 12.0
            else:
                return 10.0
        elif adr_pct < adr_min:
            # Too low (not enough movement)
            return 5.0
        else:
            # Too high (too volatile, untradeable gaps)
            return 5.0
    
    def score_sector_tailwind(self, sector_performance: float) -> float:
        """
        Score based on sector tailwind (0-10 points)
        
        Args:
            sector_performance: Sector ETF 5-day performance vs SPY (percentage)
        
        Returns:
            Score (0-10)
        """
        if sector_performance >= 2.0:
            return 10.0
        elif sector_performance >= 1.0:
            return 7.0
        elif sector_performance >= 0:
            return 5.0
        elif sector_performance >= -1.0:
            return 3.0
        else:
            return 0.0
    
    def calculate_composite_score(
        self,
        pattern_data: Dict,
        adr_pct: float,
        sector_performance: float = 0.0
    ) -> Dict:
        """
        Calculate composite score for a candidate
        
        Args:
            pattern_data: Full pattern data from pattern detector
            adr_pct: Average Daily Range percentage
            sector_performance: Sector vs SPY performance
        
        Returns:
            Dict with scores and total
        """
        # Calculate individual scores
        proximity_score = self.score_proximity_to_pivot(pattern_data['distance_to_pivot_pct'])
        trend_score = self.score_trend_quality(pattern_data['trend'])
        consolidation_score = self.score_consolidation_quality(pattern_data['consolidation'])
        volatility_score = self.score_volatility_fit(adr_pct)
        sector_score = self.score_sector_tailwind(sector_performance)
        
        # Total score (out of 100)
        total_score = (
            proximity_score +      # 30 points
            trend_score +          # 25 points
            consolidation_score +  # 20 points
            volatility_score +     # 15 points
            sector_score           # 10 points
        )
        
        return {
            'proximity_score': round(proximity_score, 2),
            'trend_score': round(trend_score, 2),
            'consolidation_score': round(consolidation_score, 2),
            'volatility_score': round(volatility_score, 2),
            'sector_score': round(sector_score, 2),
            'total_score': round(total_score, 2)
        }
    
    def rank_candidates(
        self,
        candidates: List[Dict],
        top_n: int = 10
    ) -> List[Dict]:
        """
        Rank candidates by composite score
        
        Args:
            candidates: List of candidates with pattern_data, adr, sector_performance
            top_n: Number of top candidates to return
        
        Returns:
            Sorted list of top candidates with scores
        """
        # Calculate scores for all candidates
        for candidate in candidates:
            scores = self.calculate_composite_score(
                pattern_data=candidate['pattern_data'],
                adr_pct=candidate.get('adr_pct', 6.0),
                sector_performance=candidate.get('sector_performance', 0.0)
            )
            candidate['scores'] = scores
            candidate['total_score'] = scores['total_score']
        
        # Sort by total score (descending)
        ranked = sorted(candidates, key=lambda x: x['total_score'], reverse=True)
        
        # Return top N
        return ranked[:top_n]
