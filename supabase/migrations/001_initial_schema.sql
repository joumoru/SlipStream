-- SlipStream Database Schema
-- Migration 001: Initial Schema
-- Created: 2025-10-05

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =====================================================
-- RECIPES TABLE
-- Stores strategy templates (e.g., EMA Swing Breakout)
-- =====================================================
CREATE TABLE recipes (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  name VARCHAR(100) NOT NULL UNIQUE,
  description TEXT,
  
  -- Strategy configuration (JSONB for flexibility)
  screening_config JSONB NOT NULL,      -- Pattern rules, filters, thresholds
  entry_rules JSONB NOT NULL,           -- Breakout criteria, volume requirements
  exit_rules JSONB NOT NULL,            -- Exit conditions (e.g., EMA rule)
  ai_prompts JSONB NOT NULL,            -- Prompts for Monthly Picker, Daily Monitor, Narrative
  dashboard_config JSONB NOT NULL,      -- Chart settings, metrics to display
  notification_templates JSONB NOT NULL, -- Message templates for HOLD/EXIT/etc
  
  -- Metadata
  is_active BOOLEAN DEFAULT TRUE,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Index for active recipes
CREATE INDEX idx_recipes_active ON recipes(is_active);

-- =====================================================
-- USER PROFILES TABLE
-- Extended user data (Supabase Auth handles core auth)
-- =====================================================
CREATE TABLE user_profiles (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email VARCHAR(255) NOT NULL,
  
  -- Notification channels
  notification_email VARCHAR(255),
  notification_sms VARCHAR(20),
  notification_slack_webhook TEXT,
  
  -- User preferences (JSONB for flexibility)
  preferences JSONB DEFAULT '{
    "email_enabled": true,
    "sms_enabled": false,
    "slack_enabled": false,
    "volume_multiplier": 1.5,
    "consolidation_window_min": 3,
    "consolidation_window_max": 15,
    "big_move_threshold": 6.0,
    "proximity_sweet_spot_max": 2.0,
    "market_cap_min": 5000000000,
    "volume_min": 2000000,
    "earnings_exclusion": true
  }'::JSONB,
  
  -- Metadata
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Index for email lookups
CREATE INDEX idx_user_profiles_email ON user_profiles(email);

-- =====================================================
-- USER RECIPES TABLE
-- Tracks which recipe each user has active
-- =====================================================
CREATE TABLE user_recipes (
  user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
  recipe_id UUID REFERENCES recipes(id) ON DELETE CASCADE,
  active BOOLEAN DEFAULT TRUE,
  activated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  
  PRIMARY KEY (user_id, recipe_id)
);

-- Index for active recipe lookups
CREATE INDEX idx_user_recipes_active ON user_recipes(user_id, active);

-- =====================================================
-- PICKS TABLE
-- Monthly Top-3 picks per recipe
-- =====================================================
CREATE TABLE picks (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  recipe_id UUID REFERENCES recipes(id) ON DELETE CASCADE,
  
  -- Pick details
  ticker VARCHAR(10) NOT NULL,
  pick_date DATE NOT NULL,
  rank INTEGER NOT NULL CHECK (rank >= 1 AND rank <= 3),
  
  -- Strategy metrics
  pivot_price DECIMAL(10,2) NOT NULL,
  current_price DECIMAL(10,2),
  distance_to_pivot DECIMAL(5,2), -- Percentage
  
  -- AI-generated content
  rationale JSONB NOT NULL,  -- Array of bullet points
  risk_notes TEXT,
  
  -- Raw metrics (for transparency)
  metrics JSONB NOT NULL,  -- {ema10, ema20, volume_dryup_ratio, adr, sector_score, etc.}
  
  -- Status tracking
  status VARCHAR(20) DEFAULT 'active', -- active, entered, expired
  
  -- Metadata
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for common queries
CREATE INDEX idx_picks_recipe_date ON picks(recipe_id, pick_date DESC);
CREATE INDEX idx_picks_ticker ON picks(ticker);
CREATE INDEX idx_picks_status ON picks(status);

-- Unique constraint: one rank per recipe per date
CREATE UNIQUE INDEX idx_picks_unique_rank ON picks(recipe_id, pick_date, rank);

-- =====================================================
-- POSITIONS TABLE
-- User's option positions (open and closed)
-- =====================================================
CREATE TABLE positions (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
  recipe_id UUID REFERENCES recipes(id) ON DELETE CASCADE,
  pick_id UUID REFERENCES picks(id) ON DELETE SET NULL, -- Optional: which pick led to this
  
  -- Position details
  ticker VARCHAR(10) NOT NULL,
  strike_price DECIMAL(10,2) NOT NULL,
  expiration_date DATE NOT NULL,
  contracts INTEGER NOT NULL CHECK (contracts > 0),
  
  -- Entry
  entry_price DECIMAL(10,2) NOT NULL,
  entry_date TIMESTAMP WITH TIME ZONE NOT NULL,
  entry_underlying_price DECIMAL(10,2),
  entry_notes TEXT,
  
  -- Exit
  exit_price DECIMAL(10,2),
  exit_date TIMESTAMP WITH TIME ZONE,
  exit_underlying_price DECIMAL(10,2),
  exit_reason VARCHAR(50), -- rule_triggered, manual, expired, other
  exit_notes TEXT,
  
  -- Status
  status VARCHAR(20) DEFAULT 'open', -- open, closed, expired
  
  -- P&L (calculated)
  pnl DECIMAL(10,2), -- (exit_price - entry_price) * contracts * 100
  pnl_percentage DECIMAL(5,2),
  
  -- Metadata
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for common queries
CREATE INDEX idx_positions_user_status ON positions(user_id, status);
CREATE INDEX idx_positions_ticker ON positions(ticker);
CREATE INDEX idx_positions_expiration ON positions(expiration_date);
CREATE INDEX idx_positions_recipe ON positions(recipe_id);

-- =====================================================
-- DAILY CHECKS TABLE
-- Daily monitoring results for each position
-- =====================================================
CREATE TABLE daily_checks (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  position_id UUID REFERENCES positions(id) ON DELETE CASCADE,
  
  -- Check details
  check_date DATE NOT NULL,
  
  -- Price & indicators
  close_price DECIMAL(10,2) NOT NULL,
  ema10 DECIMAL(10,2) NOT NULL,
  ema20 DECIMAL(10,2) NOT NULL,
  volume BIGINT,
  
  -- Rule evaluation
  rule_status VARCHAR(20) NOT NULL, -- HOLD, EXIT_RULE
  distance_to_ema10 DECIMAL(5,2), -- Percentage
  distance_to_ema20 DECIMAL(5,2), -- Percentage
  
  -- AI-generated content
  ai_explanation TEXT,
  context_note TEXT,
  
  -- Market context
  vix_level DECIMAL(5,2),
  vix_change DECIMAL(5,2),
  sector_etf_change DECIMAL(5,2),
  spy_change DECIMAL(5,2),
  headlines JSONB, -- Array of {title, url, published_at}
  
  -- Metadata
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for common queries
CREATE INDEX idx_daily_checks_position_date ON daily_checks(position_id, check_date DESC);
CREATE INDEX idx_daily_checks_rule_status ON daily_checks(rule_status);

-- Unique constraint: one check per position per date
CREATE UNIQUE INDEX idx_daily_checks_unique ON daily_checks(position_id, check_date);

-- =====================================================
-- NOTIFICATIONS TABLE
-- History of all notifications sent to users
-- =====================================================
CREATE TABLE notifications (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
  position_id UUID REFERENCES positions(id) ON DELETE SET NULL,
  
  -- Notification details
  type VARCHAR(50) NOT NULL, -- HOLD, EXIT, ENTRY, NEAR_PIVOT, DATA_PENDING, DTE_WARNING
  subject VARCHAR(255),
  message TEXT NOT NULL,
  
  -- Delivery
  channels JSONB DEFAULT '{"email": false, "sms": false, "slack": false}'::JSONB,
  sent_at TIMESTAMP WITH TIME ZONE,
  delivery_status VARCHAR(20) DEFAULT 'pending', -- pending, sent, failed
  error_message TEXT,
  
  -- User interaction
  read_at TIMESTAMP WITH TIME ZONE,
  
  -- Metadata
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for common queries
CREATE INDEX idx_notifications_user_created ON notifications(user_id, created_at DESC);
CREATE INDEX idx_notifications_type ON notifications(type);
CREATE INDEX idx_notifications_status ON notifications(delivery_status);

-- =====================================================
-- MONTHLY REPORTS TABLE
-- Cached monthly performance reports
-- =====================================================
CREATE TABLE monthly_reports (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
  recipe_id UUID REFERENCES recipes(id) ON DELETE CASCADE,
  
  -- Report period
  year INTEGER NOT NULL,
  month INTEGER NOT NULL CHECK (month >= 1 AND month <= 12),
  
  -- Summary data (JSONB for flexibility)
  picks_summary JSONB NOT NULL, -- Top-3 picks with outcomes
  entries_count INTEGER DEFAULT 0,
  exits_count INTEGER DEFAULT 0,
  total_pnl DECIMAL(10,2) DEFAULT 0,
  win_rate DECIMAL(5,2),
  rule_adherence_score DECIMAL(5,2), -- Percentage (target: 100%)
  
  -- Full report data
  report_data JSONB, -- Detailed breakdown
  
  -- Metadata
  generated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for common queries
CREATE INDEX idx_monthly_reports_user_date ON monthly_reports(user_id, year DESC, month DESC);

-- Unique constraint: one report per user per recipe per month
CREATE UNIQUE INDEX idx_monthly_reports_unique ON monthly_reports(user_id, recipe_id, year, month);

-- =====================================================
-- FUNCTIONS & TRIGGERS
-- =====================================================

-- Function: Update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Triggers for updated_at
CREATE TRIGGER update_recipes_updated_at BEFORE UPDATE ON recipes
  FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_user_profiles_updated_at BEFORE UPDATE ON user_profiles
  FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_picks_updated_at BEFORE UPDATE ON picks
  FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_positions_updated_at BEFORE UPDATE ON positions
  FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Function: Calculate position P&L
CREATE OR REPLACE FUNCTION calculate_position_pnl()
RETURNS TRIGGER AS $$
BEGIN
  IF NEW.exit_price IS NOT NULL AND NEW.entry_price IS NOT NULL THEN
    NEW.pnl = (NEW.exit_price - NEW.entry_price) * NEW.contracts * 100;
    NEW.pnl_percentage = ((NEW.exit_price - NEW.entry_price) / NEW.entry_price) * 100;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for P&L calculation
CREATE TRIGGER calculate_pnl_on_exit BEFORE UPDATE ON positions
  FOR EACH ROW EXECUTE FUNCTION calculate_position_pnl();

-- =====================================================
-- VIEWS (for convenience)
-- =====================================================

-- View: Active picks with current status
CREATE VIEW active_picks_view AS
SELECT 
  p.*,
  r.name as recipe_name,
  CASE 
    WHEN pos.id IS NOT NULL THEN 'entered'
    WHEN p.pick_date < CURRENT_DATE - INTERVAL '30 days' THEN 'expired'
    ELSE 'active'
  END as computed_status
FROM picks p
JOIN recipes r ON p.recipe_id = r.id
LEFT JOIN positions pos ON p.id = pos.pick_id
WHERE p.status = 'active';

-- View: Open positions with latest daily check
CREATE VIEW open_positions_view AS
SELECT 
  p.*,
  r.name as recipe_name,
  dc.check_date as last_check_date,
  dc.rule_status as last_rule_status,
  dc.close_price as last_close_price,
  dc.ema10 as last_ema10,
  dc.ema20 as last_ema20,
  dc.context_note as last_context_note,
  EXTRACT(DAY FROM p.expiration_date - CURRENT_DATE) as dte
FROM positions p
JOIN recipes r ON p.recipe_id = r.id
LEFT JOIN LATERAL (
  SELECT * FROM daily_checks 
  WHERE position_id = p.id 
  ORDER BY check_date DESC 
  LIMIT 1
) dc ON true
WHERE p.status = 'open';

-- =====================================================
-- COMMENTS (for documentation)
-- =====================================================

COMMENT ON TABLE recipes IS 'Strategy templates with screening rules, AI prompts, and configuration';
COMMENT ON TABLE user_profiles IS 'Extended user data including notification preferences';
COMMENT ON TABLE user_recipes IS 'Tracks which recipe each user has active';
COMMENT ON TABLE picks IS 'Monthly Top-3 picks generated by screening engine';
COMMENT ON TABLE positions IS 'User option positions (open and closed)';
COMMENT ON TABLE daily_checks IS 'Daily monitoring results for each position';
COMMENT ON TABLE notifications IS 'History of all notifications sent to users';
COMMENT ON TABLE monthly_reports IS 'Cached monthly performance reports';

-- =====================================================
-- INITIAL DATA
-- =====================================================

-- Create a default admin user profile (will be linked after auth user is created)
-- This is just a placeholder; actual user creation happens via Supabase Auth

-- Migration complete
SELECT 'Migration 001: Initial schema created successfully' as status;
