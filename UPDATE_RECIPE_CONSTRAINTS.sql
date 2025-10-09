-- ============================================
-- UPDATE EMA Swing Breakout Recipe (More Flexible)
-- Run in Supabase Dashboard
-- ============================================

UPDATE recipes
SET screening_config = jsonb_build_object(
    'universe', jsonb_build_object(
      'market_cap_min', 5000000000,
      'volume_min', 2000000,
      'sectors_included', jsonb_build_array('Technology', 'Healthcare', 'Consumer Discretionary', 'Communication Services', 'Industrials'),
      'exclude_earnings_month', true
    ),
    'trend_requirements', jsonb_build_object(
      'ema10_above_ema20', true,
      'ema10_slope_min', 0.3,
      'ema20_slope_min', 0.2,
      'price_above_ema20_min_pct', 1.0
    ),
    'big_move_detection', jsonb_build_object(
      'lookback_days_min', 3,
      'lookback_days_max', 20,
      'adr_multiplier', 1.8,
      'min_absolute_pct', 3.5,
      'volume_confirmation', true
    ),
    'consolidation_detection', jsonb_build_object(
      'duration_min_days', 2,
      'duration_max_days', 20,
      'must_stay_below_big_day_high', true,
      'must_stay_mostly_above_ema20', true,
      'volume_dryup_required', false,
      'volume_dryup_ratio_max', 0.90
    ),
    'pivot_calculation', jsonb_build_object(
      'method', 'consolidation_high',
      'buffer_pct', 0.0
    ),
    'volatility_fit', jsonb_build_object(
      'adr_min_pct', 4.0,
      'adr_max_pct', 10.0,
      'adr_ideal_pct', 6.5
    )
  )
WHERE name = 'EMA Swing Breakout';

-- Verify the update
SELECT name, screening_config FROM recipes WHERE name = 'EMA Swing Breakout';

