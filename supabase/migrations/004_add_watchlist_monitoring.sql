-- Migration 004: Add Watchlist Monitoring
-- Purpose: Support proper workflow for monitoring stocks in consolidation
-- Flow: Screening → Monitoring → Breakout Detection → User Entry → Position Tracking

-- =====================================================
-- UPDATE PICKS TABLE
-- Rename semantically to reflect it's a watchlist
-- Add new statuses for proper lifecycle tracking
-- =====================================================

-- Add comment to clarify purpose
COMMENT ON TABLE picks IS 'Watchlist: Stocks in consolidation being monitored for breakout. When breakout occurs, user is notified to enter position.';

-- FIRST: Update existing data to new status values BEFORE changing constraint
-- This prevents constraint violations
UPDATE picks 
SET status = 'monitoring' 
WHERE status = 'active';

UPDATE picks 
SET status = 'missed' 
WHERE status = 'expired';

-- NOW: Update status field constraint to support new workflow
-- Old: 'active', 'entered', 'expired'
-- New: 'monitoring', 'breakout_ready', 'entered', 'missed', 'failed'
ALTER TABLE picks DROP CONSTRAINT IF EXISTS picks_status_check;

ALTER TABLE picks 
  ADD CONSTRAINT picks_status_check 
  CHECK (status IN ('monitoring', 'breakout_ready', 'entered', 'missed', 'failed'));

-- =====================================================
-- ADD WATCHLIST MONITORING FIELDS
-- =====================================================

-- Add fields to track breakout detection
ALTER TABLE picks ADD COLUMN IF NOT EXISTS breakout_date DATE;
ALTER TABLE picks ADD COLUMN IF NOT EXISTS breakout_price DECIMAL(10,2);
ALTER TABLE picks ADD COLUMN IF NOT EXISTS breakout_volume BIGINT;
ALTER TABLE picks ADD COLUMN IF NOT EXISTS breakout_volume_multiplier DECIMAL(5,2);

-- Add last check timestamp
ALTER TABLE picks ADD COLUMN IF NOT EXISTS last_checked_at TIMESTAMP WITH TIME ZONE;

-- Add notes for why status changed
ALTER TABLE picks ADD COLUMN IF NOT EXISTS status_notes TEXT;

-- =====================================================
-- CREATE WATCHLIST_CHECKS TABLE
-- Daily monitoring of picks for breakout detection
-- =====================================================

CREATE TABLE IF NOT EXISTS watchlist_checks (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  pick_id UUID REFERENCES picks(id) ON DELETE CASCADE,
  
  -- Check details
  check_date DATE NOT NULL,
  
  -- Price & indicators
  close_price DECIMAL(10,2) NOT NULL,
  high_price DECIMAL(10,2) NOT NULL,
  low_price DECIMAL(10,2) NOT NULL,
  volume BIGINT NOT NULL,
  
  -- Moving averages
  ema10 DECIMAL(10,2) NOT NULL,
  ema20 DECIMAL(10,2) NOT NULL,
  
  -- Volume analysis
  volume_avg_20 BIGINT,
  volume_multiplier DECIMAL(5,2), -- Today's volume / 20-day avg
  
  -- Breakout evaluation
  distance_to_pivot_pct DECIMAL(5,2), -- How close to pivot
  breakout_detected BOOLEAN DEFAULT FALSE,
  breakout_criteria_met JSONB, -- Details: volume_ok, price_ok, trend_ok
  
  -- AI context (optional)
  context_note TEXT,
  
  -- Market context
  vix_level DECIMAL(5,2),
  sector_etf_change DECIMAL(5,2),
  spy_change DECIMAL(5,2),
  
  -- Metadata
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for common queries
CREATE INDEX idx_watchlist_checks_pick_date ON watchlist_checks(pick_id, check_date DESC);
CREATE INDEX idx_watchlist_checks_breakout ON watchlist_checks(breakout_detected, check_date DESC);

-- Unique constraint: one check per pick per date
CREATE UNIQUE INDEX idx_watchlist_checks_unique ON watchlist_checks(pick_id, check_date);

COMMENT ON TABLE watchlist_checks IS 'Daily monitoring of watchlist picks to detect breakout conditions';

-- =====================================================
-- NOTE: Existing picks already updated above before constraint change
-- =====================================================

-- No additional updates needed here since we already:
-- - Changed 'active' → 'monitoring' 
-- - Changed 'expired' → 'missed'
-- - Left 'entered' as 'entered' (already valid in new constraint)

-- =====================================================
-- UPDATE VIEWS
-- =====================================================

-- Drop old view and recreate with new logic
DROP VIEW IF EXISTS active_picks_view;

CREATE VIEW watchlist_view AS
SELECT 
  p.*,
  r.name as recipe_name,
  wc.check_date as last_check_date,
  wc.close_price as last_close_price,
  wc.distance_to_pivot_pct as last_distance_to_pivot,
  wc.volume_multiplier as last_volume_multiplier,
  wc.breakout_detected as last_breakout_detected,
  CASE 
    WHEN p.status = 'breakout_ready' THEN 'READY TO BUY'
    WHEN p.status = 'monitoring' AND wc.distance_to_pivot_pct <= 2.0 THEN 'NEAR PIVOT'
    WHEN p.status = 'monitoring' THEN 'WATCHING'
    WHEN p.status = 'entered' THEN 'POSITION OPENED'
    ELSE UPPER(p.status)
  END as display_status
FROM picks p
JOIN recipes r ON p.recipe_id = r.id
LEFT JOIN LATERAL (
  SELECT * FROM watchlist_checks 
  WHERE pick_id = p.id 
  ORDER BY check_date DESC 
  LIMIT 1
) wc ON true
WHERE p.status IN ('monitoring', 'breakout_ready', 'entered')
ORDER BY p.rank;

COMMENT ON VIEW watchlist_view IS 'Current watchlist with latest check data and display-ready status';

-- =====================================================
-- HELPER FUNCTIONS
-- =====================================================

-- Function: Mark pick as breakout ready
CREATE OR REPLACE FUNCTION mark_pick_breakout_ready(
  p_pick_id UUID,
  p_breakout_date DATE,
  p_breakout_price DECIMAL(10,2),
  p_breakout_volume BIGINT,
  p_volume_multiplier DECIMAL(5,2)
)
RETURNS void AS $$
BEGIN
  UPDATE picks
  SET 
    status = 'breakout_ready',
    breakout_date = p_breakout_date,
    breakout_price = p_breakout_price,
    breakout_volume = p_breakout_volume,
    breakout_volume_multiplier = p_volume_multiplier,
    last_checked_at = NOW(),
    status_notes = 'Breakout detected: Volume ' || p_volume_multiplier || 'x average',
    updated_at = NOW()
  WHERE id = p_pick_id;
END;
$$ LANGUAGE plpgsql;

-- Function: Mark pick as entered (when user creates position)
CREATE OR REPLACE FUNCTION mark_pick_entered(
  p_pick_id UUID,
  p_position_id UUID
)
RETURNS void AS $$
BEGIN
  UPDATE picks
  SET 
    status = 'entered',
    status_notes = 'Position opened: ' || p_position_id,
    updated_at = NOW()
  WHERE id = p_pick_id;
END;
$$ LANGUAGE plpgsql;

-- Function: Mark pick as missed (expired or failed)
CREATE OR REPLACE FUNCTION mark_pick_missed(
  p_pick_id UUID,
  p_reason TEXT DEFAULT 'Consolidation failed or opportunity missed'
)
RETURNS void AS $$
BEGIN
  UPDATE picks
  SET 
    status = 'missed',
    status_notes = p_reason,
    updated_at = NOW()
  WHERE id = p_pick_id;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- NOTIFICATIONS UPDATE
-- =====================================================

-- Update notifications to support watchlist alerts
ALTER TABLE notifications ADD COLUMN IF NOT EXISTS pick_id UUID REFERENCES picks(id) ON DELETE SET NULL;

-- Update notification types
ALTER TABLE notifications DROP CONSTRAINT IF EXISTS notifications_type_check;
ALTER TABLE notifications 
  ADD CONSTRAINT notifications_type_check 
  CHECK (type IN (
    'BREAKOUT_READY',      -- New: Breakout detected, ready to buy
    'NEAR_PIVOT',          -- Pick is approaching pivot
    'WATCHLIST_UPDATE',    -- New: General watchlist update
    'HOLD',                -- Position: Continue holding
    'EXIT',                -- Position: Exit rule triggered
    'ENTRY',               -- Position: Entry confirmation
    'DATA_PENDING',        -- Data delay
    'DTE_WARNING',         -- Option expiring soon
    'MONTHLY_PICKS'        -- Monthly screening complete
  ));

-- =====================================================
-- SUCCESS MESSAGE
-- =====================================================

SELECT 'Migration 004: Watchlist monitoring system added successfully' as status;

-- =====================================================
-- USAGE NOTES
-- =====================================================

/*
WORKFLOW:

1. SCREENING (Monthly)
   - Run screener to find stocks in consolidation
   - Insert into picks table with status='monitoring'
   - User sees these on dashboard as "Watching"

2. DAILY MONITORING (Automated)
   - For each pick with status='monitoring':
     a. Fetch current day OHLCV data
     b. Check if breakout occurred:
        - Close > pivot
        - Volume >= 1.5x average (configurable)
        - Still above both EMAs
     c. Insert into watchlist_checks table
     d. If breakout detected:
        - Call mark_pick_breakout_ready()
        - Send notification to user (type='BREAKOUT_READY')

3. USER ENTRY (Manual)
   - User receives notification
   - User decides to buy option
   - User creates position via API
   - System calls mark_pick_entered(pick_id, position_id)
   - Pick moves to 'entered' status

4. POSITION MONITORING (Automated)
   - Now monitored via daily_checks table
   - Exit rule applied (close < 10EMA AND close < 20EMA)

5. CLEANUP (Weekly)
   - Picks in 'monitoring' for >30 days → mark_pick_missed('Too old')
   - Picks where consolidation broke down → mark_pick_missed('Consolidation failed')
*/

