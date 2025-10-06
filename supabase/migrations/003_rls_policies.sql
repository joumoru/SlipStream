-- SlipStream Database Schema
-- Migration 003: Row-Level Security (RLS) Policies
-- Created: 2025-10-05

-- =====================================================
-- ENABLE ROW-LEVEL SECURITY
-- =====================================================

ALTER TABLE recipes ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_recipes ENABLE ROW LEVEL SECURITY;
ALTER TABLE picks ENABLE ROW LEVEL SECURITY;
ALTER TABLE positions ENABLE ROW LEVEL SECURITY;
ALTER TABLE daily_checks ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE monthly_reports ENABLE ROW LEVEL SECURITY;

-- =====================================================
-- RECIPES POLICIES (Public read, admin write)
-- =====================================================

-- Anyone can view active recipes
CREATE POLICY "Recipes are viewable by everyone"
  ON recipes FOR SELECT
  USING (is_active = true);

-- Only admins can insert/update/delete recipes (service role)
CREATE POLICY "Recipes are manageable by service role only"
  ON recipes FOR ALL
  USING (auth.role() = 'service_role');

-- =====================================================
-- USER PROFILES POLICIES
-- =====================================================

-- Users can view their own profile
CREATE POLICY "Users can view own profile"
  ON user_profiles FOR SELECT
  USING (auth.uid() = id);

-- Users can update their own profile
CREATE POLICY "Users can update own profile"
  ON user_profiles FOR UPDATE
  USING (auth.uid() = id);

-- Users can insert their own profile (on signup)
CREATE POLICY "Users can insert own profile"
  ON user_profiles FOR INSERT
  WITH CHECK (auth.uid() = id);

-- =====================================================
-- USER RECIPES POLICIES
-- =====================================================

-- Users can view their own recipe selections
CREATE POLICY "Users can view own recipe selections"
  ON user_recipes FOR SELECT
  USING (auth.uid() = user_id);

-- Users can insert their own recipe selections
CREATE POLICY "Users can insert own recipe selections"
  ON user_recipes FOR INSERT
  WITH CHECK (auth.uid() = user_id);

-- Users can update their own recipe selections
CREATE POLICY "Users can update own recipe selections"
  ON user_recipes FOR UPDATE
  USING (auth.uid() = user_id);

-- Users can delete their own recipe selections
CREATE POLICY "Users can delete own recipe selections"
  ON user_recipes FOR DELETE
  USING (auth.uid() = user_id);

-- =====================================================
-- PICKS POLICIES (Read-only for users)
-- =====================================================

-- Users can view picks for recipes they have access to
-- For now, all authenticated users can view all picks
CREATE POLICY "Authenticated users can view picks"
  ON picks FOR SELECT
  USING (auth.role() = 'authenticated');

-- Only service role can insert/update/delete picks (screening engine)
CREATE POLICY "Picks are manageable by service role only"
  ON picks FOR ALL
  USING (auth.role() = 'service_role');

-- =====================================================
-- POSITIONS POLICIES
-- =====================================================

-- Users can view their own positions
CREATE POLICY "Users can view own positions"
  ON positions FOR SELECT
  USING (auth.uid() = user_id);

-- Users can insert their own positions
CREATE POLICY "Users can insert own positions"
  ON positions FOR INSERT
  WITH CHECK (auth.uid() = user_id);

-- Users can update their own positions
CREATE POLICY "Users can update own positions"
  ON positions FOR UPDATE
  USING (auth.uid() = user_id);

-- Users can delete their own positions
CREATE POLICY "Users can delete own positions"
  ON positions FOR DELETE
  USING (auth.uid() = user_id);

-- =====================================================
-- DAILY CHECKS POLICIES
-- =====================================================

-- Users can view daily checks for their own positions
CREATE POLICY "Users can view own daily checks"
  ON daily_checks FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM positions
      WHERE positions.id = daily_checks.position_id
      AND positions.user_id = auth.uid()
    )
  );

-- Only service role can insert daily checks (monitoring engine)
CREATE POLICY "Daily checks are insertable by service role only"
  ON daily_checks FOR INSERT
  WITH CHECK (auth.role() = 'service_role');

-- =====================================================
-- NOTIFICATIONS POLICIES
-- =====================================================

-- Users can view their own notifications
CREATE POLICY "Users can view own notifications"
  ON notifications FOR SELECT
  USING (auth.uid() = user_id);

-- Users can update their own notifications (mark as read)
CREATE POLICY "Users can update own notifications"
  ON notifications FOR UPDATE
  USING (auth.uid() = user_id);

-- Only service role can insert notifications (notification engine)
CREATE POLICY "Notifications are insertable by service role only"
  ON notifications FOR INSERT
  WITH CHECK (auth.role() = 'service_role');

-- =====================================================
-- MONTHLY REPORTS POLICIES
-- =====================================================

-- Users can view their own reports
CREATE POLICY "Users can view own reports"
  ON monthly_reports FOR SELECT
  USING (auth.uid() = user_id);

-- Only service role can insert/update reports (report generator)
CREATE POLICY "Reports are manageable by service role only"
  ON monthly_reports FOR ALL
  USING (auth.role() = 'service_role');

-- =====================================================
-- GRANT PERMISSIONS
-- =====================================================

-- Grant usage on schema to authenticated users
GRANT USAGE ON SCHEMA public TO authenticated;
GRANT USAGE ON SCHEMA public TO service_role;

-- Grant access to tables for authenticated users
GRANT SELECT ON recipes TO authenticated;
GRANT ALL ON user_profiles TO authenticated;
GRANT ALL ON user_recipes TO authenticated;
GRANT SELECT ON picks TO authenticated;
GRANT ALL ON positions TO authenticated;
GRANT SELECT ON daily_checks TO authenticated;
GRANT SELECT, UPDATE ON notifications TO authenticated;
GRANT SELECT ON monthly_reports TO authenticated;

-- Grant full access to service role
GRANT ALL ON ALL TABLES IN SCHEMA public TO service_role;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO service_role;

-- Grant access to views
GRANT SELECT ON active_picks_view TO authenticated;
GRANT SELECT ON open_positions_view TO authenticated;

-- =====================================================
-- VERIFY RLS IS ENABLED
-- =====================================================

SELECT 
  schemaname,
  tablename,
  rowsecurity
FROM pg_tables
WHERE schemaname = 'public'
AND tablename IN ('recipes', 'user_profiles', 'user_recipes', 'picks', 'positions', 'daily_checks', 'notifications', 'monthly_reports')
ORDER BY tablename;

-- Migration complete
SELECT 'Migration 003: Row-Level Security policies applied successfully' as status;
