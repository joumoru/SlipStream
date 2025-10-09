-- ============================================
-- CREATE SCREENING HISTORY TABLE
-- Run in Supabase Dashboard
-- ============================================
-- This tracks ALL screened stocks (pass or fail)
-- so we don't re-screen the same stocks

CREATE TABLE IF NOT EXISTS screening_history (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  recipe_id UUID NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
  ticker TEXT NOT NULL,
  screened_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  screening_week DATE NOT NULL, -- Monday of the week (e.g. '2025-10-06' for week of Oct 6-12)
  result TEXT NOT NULL CHECK (result IN ('picked', 'rejected')),
  rejection_reason TEXT, -- e.g. 'No big move', 'Trend failed', etc
  
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for fast lookups
CREATE INDEX idx_screening_history_recipe_week 
ON screening_history(recipe_id, screening_week);

CREATE INDEX idx_screening_history_ticker 
ON screening_history(ticker, screening_week);

-- Unique constraint: Can't screen same ticker twice in same week
CREATE UNIQUE INDEX unique_screening_per_week 
ON screening_history(recipe_id, ticker, screening_week);

-- View to quickly see what's been screened this week
CREATE OR REPLACE VIEW weekly_screening_summary AS
SELECT 
  recipe_id,
  screening_week,
  COUNT(*) as total_screened,
  COUNT(*) FILTER (WHERE result = 'picked') as picks_generated,
  COUNT(*) FILTER (WHERE result = 'rejected') as rejected,
  ARRAY_AGG(ticker ORDER BY screened_at) as tickers_screened
FROM screening_history
GROUP BY recipe_id, screening_week
ORDER BY screening_week DESC;

-- Function to clean up old screening history (keeps current week only)
CREATE OR REPLACE FUNCTION cleanup_old_screening_history()
RETURNS void AS $$
DECLARE
  current_week_start DATE;
BEGIN
  -- Get Monday of current week
  current_week_start := DATE_TRUNC('week', CURRENT_DATE)::DATE;
  
  -- Delete history older than current week
  DELETE FROM screening_history
  WHERE screening_week < current_week_start;
  
  RAISE NOTICE 'Cleaned up old screening history (kept current week only)';
END;
$$ LANGUAGE plpgsql;

-- Manual cleanup (run this to clean old data now)
SELECT cleanup_old_screening_history();

-- Verify
SELECT 'Screening history table created!' as status;

