-- SlipStream Database Schema
-- Migration 002: Seed Recipe #1 - EMA Swing Breakout
-- Created: 2025-10-05

-- =====================================================
-- RECIPE #1: EMA SWING BREAKOUT
-- The core strategy for SlipStream
-- =====================================================

INSERT INTO recipes (
  name,
  description,
  screening_config,
  entry_rules,
  exit_rules,
  ai_prompts,
  dashboard_config,
  notification_templates
) VALUES (
  'EMA Swing Breakout',
  
  -- Description
  'Momentum-based swing trading strategy that identifies stocks in strong trends (10EMA > 20EMA) that have made a big move, consolidated with volume dry-up, and are ready to break out. Entry on heavy volume breakout; exit on first close below both EMAs.',
  
  -- Screening Config
  jsonb_build_object(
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
  ),
  
  -- Entry Rules
  jsonb_build_object(
    'breakout_criteria', jsonb_build_object(
      'close_above_pivot', true,
      'volume_multiplier_min', 1.4,
      'volume_multiplier_ideal', 1.5,
      'intraday_confirmation', false
    ),
    'instrument', jsonb_build_object(
      'type', 'call_option',
      'dte_target', 30,
      'dte_range_min', 25,
      'dte_range_max', 35,
      'strike_selection', 'near_atm',
      'strike_range', '0.95-1.05'
    ),
    'position_sizing', jsonb_build_object(
      'method', 'user_defined',
      'notes', 'User determines contract quantity based on risk tolerance'
    )
  ),
  
  -- Exit Rules
  jsonb_build_object(
    'hard_rules', jsonb_build_array(
      jsonb_build_object(
        'name', 'dual_ema_break',
        'description', 'First daily close below BOTH 10EMA and 20EMA',
        'condition', 'close < ema10 AND close < ema20',
        'action', 'sell_next_open',
        'override_allowed', false,
        'priority', 1
      )
    ),
    'soft_rules', jsonb_build_array(
      jsonb_build_object(
        'name', 'dte_warning',
        'description', 'Option approaching expiration',
        'condition', 'dte <= 7',
        'action', 'warn_user',
        'priority', 2
      ),
      jsonb_build_object(
        'name', 'false_breakout_caution',
        'description', 'Price closes back below pivot but above one EMA',
        'condition', 'close < pivot AND (close > ema10 OR close > ema20)',
        'action', 'add_context_note',
        'priority', 3
      )
    ),
    'execution', jsonb_build_object(
      'timing', 'next_market_open',
      'order_type', 'market',
      'notes', 'Exit at market open following the signal'
    )
  ),
  
  -- AI Prompts (using jsonb_build_object to avoid escaping issues)
  jsonb_build_object(
    'monthly_picker', jsonb_build_object(
      'system_prompt', 'You are an expert equity analyst specializing in technical analysis and momentum trading. Your role is to evaluate stock candidates for a swing trading strategy and select the Top 3 most promising setups. You provide clear, concise rationales that combine technical merit with risk awareness.',
      'user_prompt_template', 'Analyze these {candidate_count} stocks that meet our EMA Swing Breakout criteria. Each has: 10EMA > 20EMA, a recent big move, and is consolidating with volume dry-up near a pivot level.

CANDIDATES:
{candidates_json}

MARKET CONTEXT:
- VIX: {vix_level}
- SPY trend: {spy_trend}
- Sector flows: {sector_summary}

SELECT EXACTLY 3 TICKERS and rank them 1-3. For each, provide:
1. Pivot level (the breakout price to watch)
2. 3-5 bullet points explaining why this setup is compelling (trend quality, volume behavior, sector context, timing)
3. 1-2 risk considerations (what could go wrong)

Format as JSON: [{"rank": 1, "ticker": "...", "pivot": ..., "rationale": [...], "risks": "..."}]',
      'temperature', 0.3,
      'max_tokens', 1500
    ),
    'daily_monitor', jsonb_build_object(
      'system_prompt', 'You are a disciplined trading assistant. Your job is to confirm whether a position meets the exit rule (close below BOTH 10EMA and 20EMA) and provide a brief, factual explanation. You never override the rule with opinions.',
      'user_prompt_template', 'Position: {ticker} {strike}C exp {expiration}
Today close: ${close_price}
10EMA: ${ema10}
20EMA: ${ema20}

Rule: Exit if close < 10EMA AND close < 20EMA
Status: {rule_status}

Provide a one-sentence explanation of the status (e.g., "Close is 2.3% above 10EMA and 3.1% above 20EMA; trend intact" or "Close fell below both EMAs; exit rule triggered").',
      'temperature', 0.2,
      'max_tokens', 100
    ),
    'narrative_summarizer', jsonb_build_object(
      'system_prompt', 'You are a market context analyst. Provide brief, relevant context about news and market conditions that could affect a stock position. Stay factual, avoid hype or fear. Maximum 120 words.',
      'user_prompt_template', 'Stock: {ticker}
Recent headlines:
{headlines}

Market context:
- VIX: {vix_level} ({vix_change})
- Sector ETF: {sector_change}
- SPY: {spy_change}

Summarize what matters for this position. What changed? Why might it matter? Does it alter expectations (but not the exit rule)? Keep it under 120 words.',
      'temperature', 0.4,
      'max_tokens', 200
    )
  ),
  
  -- Dashboard Config
  jsonb_build_object(
    'picks_display', jsonb_build_object(
      'chart_type', 'candlestick',
      'chart_period_days', 60,
      'indicators', jsonb_build_array('ema10', 'ema20', 'volume', 'pivot_line'),
      'highlight_zones', jsonb_build_array('big_move_day', 'consolidation_range'),
      'metrics_shown', jsonb_build_array('pivot', 'distance_to_pivot', 'volume_dryup_ratio', 'adr', 'sector')
    ),
    'positions_display', jsonb_build_object(
      'chart_type', 'candlestick',
      'chart_period_days', 45,
      'indicators', jsonb_build_array('ema10', 'ema20', 'volume', 'entry_marker'),
      'metrics_shown', jsonb_build_array('rule_status', 'dte', 'distance_to_ema10', 'distance_to_ema20', 'pnl'),
      'alert_thresholds', jsonb_build_object(
        'dte_warning', 7,
        'dte_critical', 3
      )
    ),
    'theme', jsonb_build_object(
      'primary_color', '#1E40AF',
      'accent_color', '#10B981',
      'warning_color', '#F59E0B',
      'danger_color', '#EF4444',
      'ema10_color', '#3B82F6',
      'ema20_color', '#F97316',
      'pivot_color', '#10B981'
    )
  ),
  
  -- Notification Templates
  jsonb_build_object(
    'monthly_watchlist', jsonb_build_object(
      'subject', 'Your Top 3 for {month}',
      'body', '**Top 3 for {month}**

{picks_list}

*Earnings in {month} are excluded.*

**Plan:** Buy 30-DTE ATM call **only on** breakout with heavy volume (≥1.5× avg). Exit on **first daily close < 10 & 20 EMA**.'
    ),
    'entry_confirmation', jsonb_build_object(
      'subject', 'Entered: {ticker} 30-DTE Calls',
      'body', '**Entered: {ticker} 30-DTE Calls**

Underlying broke **${pivot}** on heavy volume (≈{volume_multiplier}× 20-day). Trend: 10>20 EMA.

**Rule now active:** Hold while daily close stays above **both** EMAs. Sell next open after the **first close below both**.

*(Context)* {market_context}'
    ),
    'daily_hold', jsonb_build_object(
      'subject', '{ticker}: HOLD - Trend Intact',
      'body', '**HOLD (Rule OK)** — Close is {distance_to_ema10}% above 10EMA and {distance_to_ema20}% above 20EMA. Trend intact.

**Context:** {context_note}

**Next:** Keep holding unless we print a daily close **below both** EMAs.'
    ),
    'daily_exit', jsonb_build_object(
      'subject', '{ticker}: EXIT RULE TRIGGERED',
      'body', '**EXIT RULE TRIGGERED** — Today close **fell below 10EMA & 20EMA**.

**Action:** Sell next open per plan (no attempt to catch a bounce).

**Context:** {context_note}

**Note:** Rule has priority over narrative.'
    ),
    'near_pivot', jsonb_build_object(
      'subject', '{ticker}: Near Pivot',
      'body', '**Near Pivot** — Price is {distance_to_pivot}% below **${pivot}** with {volume_description} intraday volume. Watch for a decisive close **through** pivot on ≥1.5× avg volume.'
    ),
    'data_pending', jsonb_build_object(
      'subject', 'Data Delay - Holding Status',
      'body', '**Data delay** from provider—holding last status. No action changes until we confirm today close.'
    ),
    'dte_warning', jsonb_build_object(
      'subject', '{ticker}: Option Expiring Soon',
      'body', '**{ticker}** option expires in **{dte} days**. Review position and plan exit if needed.

Current status: {rule_status}
Last close: ${close_price} (10EMA: ${ema10}, 20EMA: ${ema20})'
    )
  )
);

-- =====================================================
-- VERIFY INSERTION
-- =====================================================

SELECT 
  id,
  name,
  description,
  is_active,
  created_at
FROM recipes
WHERE name = 'EMA Swing Breakout';

-- Migration complete
SELECT 'Migration 002: Recipe #1 (EMA Swing Breakout) seeded successfully' as status;