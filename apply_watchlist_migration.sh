#!/bin/bash
#
# Apply Watchlist Workflow Migration
# This script applies the database changes needed for proper watchlist monitoring
#

echo "=========================================="
echo "SlipStream: Watchlist Workflow Migration"
echo "=========================================="
echo ""

# Get Supabase credentials from backend/.env
if [ ! -f "backend/.env" ]; then
    echo "❌ Error: backend/.env file not found"
    echo "Please make sure you're in the SlipStream root directory"
    exit 1
fi

# Extract Supabase URL
SUPABASE_URL=$(grep "^SUPABASE_URL=" backend/.env | cut -d '=' -f2 | tr -d ' ')

if [ -z "$SUPABASE_URL" ]; then
    echo "❌ Error: SUPABASE_URL not found in backend/.env"
    exit 1
fi

# Extract project reference from URL
PROJECT_REF=$(echo "$SUPABASE_URL" | sed 's/https:\/\/\([^.]*\).*/\1/')

echo "📊 Detected Supabase Project: $PROJECT_REF"
echo ""
echo "⚠️  IMPORTANT:"
echo "   This migration will modify your database schema."
echo "   It will:"
echo "   - Add new 'watchlist_checks' table"
echo "   - Update 'picks' table with new columns and statuses"
echo "   - Update existing picks from 'active' to 'monitoring'"
echo "   - Create helper functions for status management"
echo ""
echo "   Backup recommended (but changes are safe and reversible)"
echo ""

read -p "Do you want to proceed? (yes/no): " CONFIRM

if [ "$CONFIRM" != "yes" ]; then
    echo "Migration cancelled."
    exit 0
fi

echo ""
echo "📝 Instructions to apply migration:"
echo ""
echo "OPTION 1 - Via Supabase Dashboard (Recommended):"
echo "  1. Go to: https://supabase.com/dashboard/project/$PROJECT_REF/sql"
echo "  2. Click 'New Query'"
echo "  3. Copy and paste the contents of: supabase/migrations/004_add_watchlist_monitoring.sql"
echo "  4. Click 'Run'"
echo "  5. Verify: 'Migration 004: Watchlist monitoring system added successfully'"
echo ""
echo "OPTION 2 - Via psql (if you have it installed):"
echo "  You'll need your database password from Supabase Dashboard > Settings > Database"
echo ""
echo "  psql -h db.$PROJECT_REF.supabase.co -U postgres -d postgres -f supabase/migrations/004_add_watchlist_monitoring.sql"
echo ""
echo "OPTION 3 - Via Supabase CLI (if installed):"
echo "  supabase db push"
echo ""
echo "=========================================="
echo ""
echo "After migration is complete:"
echo "1. Restart your backend server"
echo "2. Hard refresh your browser (Cmd+Shift+R)"
echo "3. Check dashboard - picks should show as 'Monitoring'"
echo ""
echo "For full details, see: WATCHLIST_WORKFLOW_UPDATE.md"
echo ""

