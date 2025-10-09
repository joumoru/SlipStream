-- ============================================
-- MIGRATE SCREENING HISTORY TO WEEKLY
-- Run in Supabase Dashboard
-- ============================================
-- Changes: screening_month → screening_week
-- Changes: unique constraint from monthly to weekly

-- Step 1: Drop existing unique constraint (if exists)
DROP INDEX IF EXISTS unique_screening_per_month;

-- Step 2: Rename column from screening_month to screening_week
-- (If column is named screening_month, rename it)
DO $$ 
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'screening_history' 
        AND column_name = 'screening_month'
    ) THEN
        ALTER TABLE screening_history 
        RENAME COLUMN screening_month TO screening_week;
        
        RAISE NOTICE 'Renamed screening_month to screening_week';
    ELSE
        RAISE NOTICE 'Column already named screening_week, skipping rename';
    END IF;
END $$;

-- Step 3: Drop old indexes
DROP INDEX IF EXISTS idx_screening_history_recipe_month;
DROP INDEX IF EXISTS idx_screening_history_ticker;

-- Step 4: Create new indexes for weekly tracking
CREATE INDEX IF NOT EXISTS idx_screening_history_recipe_week 
ON screening_history(recipe_id, screening_week);

CREATE INDEX IF NOT EXISTS idx_screening_history_ticker_week
ON screening_history(ticker, screening_week);

-- Step 5: Create new unique constraint (weekly, not monthly)
CREATE UNIQUE INDEX IF NOT EXISTS unique_screening_per_week 
ON screening_history(recipe_id, ticker, screening_week);

-- Step 6: Update existing data to use Monday of week
-- Convert any existing dates to Monday of their week
UPDATE screening_history
SET screening_week = DATE_TRUNC('week', screening_week)::DATE
WHERE DATE_TRUNC('week', screening_week)::DATE != screening_week;

-- Step 7: Create/update the view
DROP VIEW IF EXISTS monthly_screening_summary;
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

-- Step 8: Create/update cleanup function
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

-- Step 9: Run cleanup to remove old data
SELECT cleanup_old_screening_history();

-- Step 10: Verify migration
SELECT 
  'Migration complete!' as status,
  COUNT(*) as remaining_records,
  MIN(screening_week) as oldest_week,
  MAX(screening_week) as newest_week
FROM screening_history;

-- Show current week's data
SELECT * FROM weekly_screening_summary LIMIT 5;

