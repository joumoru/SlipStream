-- ============================================
-- CLEANUP OLD SCREENING HISTORY
-- Run in Supabase Dashboard (manually or on schedule)
-- ============================================

-- Option 1: Manual cleanup (run anytime)
-- Deletes all screening history from previous weeks
-- Keeps ONLY current week's data (Monday-Sunday)

-- Get Monday of current week
WITH current_week AS (
  SELECT DATE_TRUNC('week', CURRENT_DATE)::DATE as week_start
)
DELETE FROM screening_history
WHERE screening_week < (SELECT week_start FROM current_week);

-- Show what's left
SELECT 
  screening_week as week_starting,
  TO_CHAR(screening_week, 'Mon DD') || ' - ' || 
    TO_CHAR(screening_week + INTERVAL '6 days', 'Mon DD') as week_range,
  COUNT(*) as stocks_screened,
  COUNT(*) FILTER (WHERE result = 'picked') as picks,
  COUNT(*) FILTER (WHERE result = 'rejected') as rejected
FROM screening_history
GROUP BY screening_week
ORDER BY screening_week DESC;

-- ============================================
-- Expected Result:
-- ============================================
-- Only current week (Monday-Sunday) should remain
-- All previous weeks deleted
--
-- Example output:
--   week_starting | week_range        | stocks_screened | picks | rejected
--   2025-10-06    | Oct 06 - Oct 12   |      75         |   5   |    70
--
-- (Current week kept, previous weeks deleted)
-- ============================================
