# 🚀 SlipStream Setup Guide

Welcome! This guide will help you get SlipStream up and running.

## 📋 Prerequisites

Before you begin, ensure you have:

- **Python 3.11+** installed
- **Node.js 18+** and npm installed
- **Supabase account** (free tier works for development)
- **Polygon.io API key** (Premium tier recommended, ~$200/mo)
- **OpenAI API key** (GPT-4 access)
- **Email service** (SendGrid or Resend)

---

## 🗄️ Step 1: Database Setup (Supabase)

### 1.1 Create Supabase Project

1. Go to [supabase.com](https://supabase.com)
2. Create a new project
3. Note your **Project URL** and **API Keys**:
   - `Project URL`: https://xxxxx.supabase.co
   - `anon/public key`: For frontend
   - `service_role key`: For backend (keep secret!)

### 1.2 Run Database Migrations

1. Open your Supabase project dashboard
2. Go to **SQL Editor**
3. Run the following files in order:

**Migration 1: Initial Schema**
```sql
-- Copy and paste contents of:
supabase/migrations/001_initial_schema.sql
```

**Migration 2: Seed Recipe #1**
```sql
-- Copy and paste contents of:
supabase/migrations/002_seed_recipes.sql
```

**Migration 3: Row-Level Security**
```sql
-- Copy and paste contents of:
supabase/migrations/003_rls_policies.sql
```

### 1.3 Verify Setup

Run this query to verify:
```sql
SELECT * FROM recipes WHERE name = 'EMA Swing Breakout';
```

You should see one row with your recipe configuration.

---

## 🐍 Step 2: Backend Setup (Flask)

### 2.1 Install Dependencies

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2.2 Configure Environment Variables

Create `.env` file in `backend/` directory:

```bash
cp .env.example .env
```

Edit `.env` and fill in your API keys:

```env
# Supabase
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_SERVICE_KEY=your-service-role-key-here

# Polygon.io
POLYGON_API_KEY=your-polygon-api-key-here

# OpenAI
OPENAI_API_KEY=your-openai-api-key-here

# Email (choose one)
SENDGRID_API_KEY=your-sendgrid-api-key-here
# OR
RESEND_API_KEY=your-resend-api-key-here
EMAIL_FROM_ADDRESS=noreply@slipstream.app
EMAIL_FROM_NAME=SlipStream

# Flask
FLASK_ENV=development
FLASK_SECRET_KEY=your-random-secret-key-here
FLASK_DEBUG=True

# App
APP_NAME=SlipStream
APP_URL=http://localhost:3000
API_URL=http://localhost:5000

# Timezone
TZ=America/New_York

# Logging
LOG_LEVEL=INFO
```

### 2.3 Run Backend Locally

```bash
cd backend
python api/index.py
```

Backend should start on `http://localhost:5000`

### 2.4 Test Backend

```bash
curl http://localhost:5000/api/health
```

Should return:
```json
{
  "status": "healthy",
  "service": "SlipStream API",
  "version": "1.0.0"
}
```

---

## ⚛️ Step 3: Frontend Setup (Next.js)

### 3.1 Install Dependencies

```bash
cd frontend
npm install
```

### 3.2 Configure Environment Variables

Create `.env.local` file in `frontend/` directory:

```bash
cp .env.local.example .env.local
```

Edit `.env.local`:

```env
NEXT_PUBLIC_SUPABASE_URL=https://xxxxx.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key-here
NEXT_PUBLIC_API_URL=http://localhost:5000
```

### 3.3 Run Frontend Locally

```bash
cd frontend
npm run dev
```

Frontend should start on `http://localhost:3000`

---

## 🧪 Step 4: Test the System

### 4.1 Create a Test User

1. Go to `http://localhost:3000`
2. Sign up with email/password (Supabase Auth)
3. You'll be redirected to the dashboard

### 4.2 Run Test Screening

Use the API to run a test screening on a few tickers:

```bash
curl -X POST http://localhost:5000/api/screening/run \
  -H "Content-Type: application/json" \
  -H "X-User-ID: your-user-id-here" \
  -d '{
    "recipe_id": "your-recipe-id-here",
    "test_mode": true,
    "test_tickers": ["NVDA", "AAPL", "MSFT", "TSLA", "AMD"]
  }'
```

This will:
- Screen the 5 tickers
- Detect patterns
- Rank them
- Use AI to select Top 3
- Return results (without saving)

### 4.3 View Results

Check the dashboard at `http://localhost:3000` to see your Top-3 picks!

---

## 🚀 Step 5: Deploy to Production

### 5.1 Deploy Backend (Vercel)

```bash
cd backend
vercel --prod
```

Set environment variables in Vercel dashboard:
- All variables from `.env`
- Make sure to use production Supabase credentials

### 5.2 Deploy Frontend (Vercel)

```bash
cd frontend
vercel --prod
```

Set environment variables in Vercel dashboard:
- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`
- `NEXT_PUBLIC_API_URL` (your backend Vercel URL)

### 5.3 Set Up Scheduled Jobs

For daily monitoring and monthly screening, you have two options:

**Option A: Vercel Cron Jobs** (Recommended)

Add to `backend/vercel.json`:
```json
{
  "crons": [
    {
      "path": "/api/monitoring/run",
      "schedule": "30 16 * * 1-5"
    },
    {
      "path": "/api/screening/run",
      "schedule": "0 6 1 * *"
    }
  ]
}
```

**Option B: GitHub Actions**

Create `.github/workflows/daily-monitoring.yml`:
```yaml
name: Daily Monitoring
on:
  schedule:
    - cron: '30 16 * * 1-5'  # 4:30 PM ET, weekdays
jobs:
  monitor:
    runs-on: ubuntu-latest
    steps:
      - name: Trigger monitoring
        run: |
          curl -X POST ${{ secrets.API_URL }}/api/monitoring/run \
            -H "Authorization: Bearer ${{ secrets.ADMIN_TOKEN }}"
```

---

## 📊 Step 6: Using SlipStream

### Monthly Workflow

1. **First week of month**: System runs screening automatically
2. **Top-3 picks** appear on your dashboard with:
   - Pivot levels
   - AI rationales
   - Risk considerations
   - Charts
3. **Watch for breakouts** on heavy volume (≥1.5× avg)
4. **Enter position** when breakout occurs:
   - Buy 30-DTE near-ATM call
   - Log entry in dashboard
5. **Daily monitoring** begins automatically

### Daily Workflow

1. **After market close** (~4:30 PM ET): System checks positions
2. **You receive email** with HOLD or EXIT signal
3. **HOLD**: Keep position, read context note
4. **EXIT**: Sell next open (rule triggered: close < both EMAs)
5. **Log exit** in dashboard

---

## 🔧 Troubleshooting

### Backend won't start

- Check Python version: `python --version` (should be 3.11+)
- Verify all dependencies installed: `pip list`
- Check `.env` file exists and has all required variables
- Look for errors in terminal

### Frontend won't start

- Check Node version: `node --version` (should be 18+)
- Clear cache: `rm -rf .next && npm run dev`
- Verify `.env.local` file exists
- Check browser console for errors

### Database errors

- Verify Supabase credentials in `.env`
- Check RLS policies are enabled
- Ensure migrations ran successfully
- Test connection: `curl https://your-project.supabase.co/rest/v1/`

### API errors

- Check backend is running: `curl http://localhost:5000/api/health`
- Verify API_URL in frontend `.env.local`
- Check CORS settings in Flask
- Look at browser Network tab for failed requests

### Screening returns no candidates

- Check Polygon.io API key is valid
- Verify you have sufficient API quota
- Try test mode with known tickers
- Check screening config thresholds (might be too strict)

### AI errors

- Verify OpenAI API key is valid
- Check you have GPT-4 access
- Monitor API usage/quotas
- Review prompts in recipe config

---

## 📚 Next Steps

1. **Customize Recipe**: Edit screening thresholds in Settings
2. **Add More Recipes**: Create new strategies (v2 feature)
3. **Set Up Notifications**: Configure SMS/Slack in Settings
4. **Backtest**: Run historical screenings to validate strategy
5. **Monitor Performance**: Review monthly reports

---

## 🆘 Support

- **Documentation**: See `SLIPSTREAM_REFERENCE.md` for complete system details
- **Issues**: Check GitHub issues or create new one
- **API Docs**: Coming soon (Swagger/OpenAPI)

---

## 🎯 Quick Reference

### Important Files

- **Backend Entry**: `backend/api/index.py`
- **Frontend Entry**: `frontend/app/page.tsx`
- **Database Schema**: `supabase/migrations/001_initial_schema.sql`
- **Recipe Config**: `supabase/migrations/002_seed_recipes.sql`
- **API Client**: `frontend/lib/api-client.ts`
- **Supabase Client**: `backend/data/supabase_client.py`

### Key Commands

```bash
# Backend
cd backend && python api/index.py

# Frontend
cd frontend && npm run dev

# Deploy
vercel --prod

# Run screening (test)
curl -X POST http://localhost:5000/api/screening/run -H "Content-Type: application/json" -d '{"recipe_id":"xxx","test_mode":true,"test_tickers":["NVDA"]}'

# Check health
curl http://localhost:5000/api/health
```

---

**Built with ❤️ for disciplined traders**

*SlipStream v1.0 - October 2025*
