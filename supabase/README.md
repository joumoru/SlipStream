# Supabase Database Setup

This directory contains all SQL migrations for SlipStream's database schema.

## 📋 Migration Order

Run these files in your Supabase SQL Editor in the following order:

1. **001_initial_schema.sql** - Core tables (recipes, users, positions, picks, etc.)
2. **002_seed_recipes.sql** - Recipe #1: EMA Swing Breakout
3. **003_rls_policies.sql** - Row-Level Security policies

## 🗄️ Database Schema

### Core Tables

- **recipes** - Strategy templates (screening rules, AI prompts, etc.)
- **user_profiles** - Extended user data (notification preferences)
- **user_recipes** - User's active recipe selection
- **picks** - Monthly Top-3 picks per recipe
- **positions** - User's open/closed option positions
- **daily_checks** - Daily monitoring results (HOLD/EXIT status)
- **notifications** - Notification history
- **monthly_reports** - Generated monthly performance reports

### Relationships

```
recipes
  ├── user_recipes (many-to-many with users)
  ├── picks (one-to-many)
  └── positions (one-to-many)

positions
  ├── daily_checks (one-to-many)
  ├── notifications (one-to-many)
  └── picks (many-to-one, optional)

users (auth.users)
  ├── user_profiles (one-to-one)
  ├── user_recipes (one-to-many)
  ├── positions (one-to-many)
  └── notifications (one-to-many)
```

## 🔐 Security

Row-Level Security (RLS) is enabled on all tables. Users can only:
- View their own positions, notifications, and reports
- View all recipes (public)
- View picks for their active recipe

## 🔄 Running Migrations

### Option 1: Supabase Dashboard (Recommended)

1. Go to your Supabase project
2. Navigate to SQL Editor
3. Create a new query
4. Copy contents of each migration file
5. Run in order

### Option 2: Supabase CLI

```bash
# Install Supabase CLI
npm install -g supabase

# Link to your project
supabase link --project-ref your-project-ref

# Run migrations
supabase db push
```

## 🧪 Testing

After running migrations, verify:

```sql
-- Check tables exist
SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'public';

-- Check Recipe #1 exists
SELECT * FROM recipes WHERE name = 'EMA Swing Breakout';

-- Check RLS is enabled
SELECT tablename, rowsecurity 
FROM pg_tables 
WHERE schemaname = 'public';
```

## 📝 Notes

- All timestamps are in UTC
- Prices are stored as DECIMAL(10,2)
- JSONB columns store structured configuration data
- Indexes are created for common query patterns
