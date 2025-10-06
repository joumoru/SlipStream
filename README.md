# 🎯 SlipStream - AI-Assisted Swing Trading System

SlipStream is a production-ready web application that combines algorithmic screening with AI-powered analysis to help traders execute rule-based swing trading strategies using options.

## 🏗️ Architecture

- **Backend**: Python Flask (serverless functions on Vercel)
- **Frontend**: Next.js 14 with TypeScript (App Router)
- **Database**: Supabase (PostgreSQL)
- **Data**: Polygon.io (market data, news, earnings)
- **AI**: OpenAI GPT-4 (ranking, analysis, summaries)
- **Notifications**: Email (SendGrid/Resend)

## 📁 Project Structure

```
SlipStream/
├── backend/                    # Flask API
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes/            # API endpoints
│   │   ├── services/          # Business logic
│   │   └── models/            # Data models
│   ├── data/
│   │   ├── polygon_client.py  # Polygon.io integration
│   │   └── supabase_client.py # Database client
│   ├── ai/
│   │   └── openai_client.py   # OpenAI integration
│   ├── screening/
│   │   ├── pattern_detector.py
│   │   ├── ranking.py
│   │   └── screener.py
│   ├── monitoring/
│   │   ├── rule_checker.py
│   │   └── monitor.py
│   ├── notifications/
│   │   └── email_sender.py
│   ├── recipes/
│   │   └── recipe_engine.py
│   ├── requirements.txt
│   └── vercel.json
│
├── frontend/                   # Next.js app
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx
│   │   ├── dashboard/
│   │   ├── settings/
│   │   └── reports/
│   ├── components/
│   │   ├── ui/                # shadcn/ui components
│   │   ├── dashboard/
│   │   ├── picks/
│   │   ├── positions/
│   │   └── charts/
│   ├── lib/
│   │   ├── api-client.ts
│   │   ├── supabase.ts
│   │   └── utils.ts
│   ├── package.json
│   └── next.config.js
│
├── supabase/
│   ├── migrations/
│   │   ├── 001_initial_schema.sql
│   │   ├── 002_seed_recipes.sql
│   │   └── 003_rls_policies.sql
│   └── README.md
│
├── SLIPSTREAM_REFERENCE.md    # Complete system documentation
├── .gitignore
└── README.md
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Supabase account
- Polygon.io API key (Premium tier recommended)
- OpenAI API key (GPT-4 access)
- SendGrid or Resend API key

### 1. Clone and Setup

```bash
cd SlipStream
```

### 2. Database Setup

Run the SQL migrations in your Supabase project:

```bash
# In Supabase SQL Editor, run files in order:
# 1. supabase/migrations/001_initial_schema.sql
# 2. supabase/migrations/002_seed_recipes.sql
# 3. supabase/migrations/003_rls_policies.sql
```

### 3. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Edit .env with your API keys
```

### 4. Frontend Setup

```bash
cd frontend
npm install

# Create .env.local file
cp .env.example .env.local
# Edit .env.local with your Supabase credentials
```

### 5. Run Locally

**Backend:**
```bash
cd backend
flask run --port 5000
```

**Frontend:**
```bash
cd frontend
npm run dev
```

Visit `http://localhost:3000`

## 🔑 Environment Variables

### Backend (.env)

```env
# Supabase
SUPABASE_URL=your_supabase_url
SUPABASE_SERVICE_KEY=your_service_role_key

# Polygon.io
POLYGON_API_KEY=your_polygon_api_key

# OpenAI
OPENAI_API_KEY=your_openai_api_key

# Email
SENDGRID_API_KEY=your_sendgrid_api_key
# OR
RESEND_API_KEY=your_resend_api_key

# App
FLASK_ENV=development
FLASK_SECRET_KEY=your_secret_key
```

### Frontend (.env.local)

```env
NEXT_PUBLIC_SUPABASE_URL=your_supabase_url
NEXT_PUBLIC_SUPABASE_ANON_KEY=your_anon_key
NEXT_PUBLIC_API_URL=http://localhost:5000
```

## 📦 Deployment

### Vercel (Recommended)

**Backend:**
```bash
cd backend
vercel --prod
```

**Frontend:**
```bash
cd frontend
vercel --prod
```

Set environment variables in Vercel dashboard for both projects.

### Scheduled Jobs

Set up Vercel Cron Jobs or use external service (GitHub Actions, etc.):

- **Daily Monitoring**: Every weekday at 4:30 PM ET
- **Monthly Screening**: 1st business day of month at 6:00 AM ET
- **Data Refresh**: Daily at 2:00 AM ET

## 🎨 Features

### Phase 1 (Weeks 1-2) ✅
- ✅ Recipe system architecture
- ✅ Monthly screening with AI-powered Top-3 picks
- ✅ Beautiful dashboard with charts
- ✅ EMA Swing Breakout recipe

### Phase 2 (Weeks 3-4)
- Position tracking (entry/exit logging)
- Daily monitoring with HOLD/EXIT signals
- Email notifications
- AI-powered context notes

### Phase 3 (Weeks 5-6)
- Settings page (thresholds, preferences)
- Monthly reports & trade cards
- Edge case handling
- Onboarding flow

### Phase 4 (Weeks 7-8)
- Production polish
- Error handling & logging
- Performance optimization
- Comprehensive testing

## 📚 Documentation

- **[SLIPSTREAM_REFERENCE.md](./SLIPSTREAM_REFERENCE.md)** - Complete system documentation
- **[Supabase Schema](./supabase/README.md)** - Database structure
- **API Documentation** - Coming soon (Swagger/OpenAPI)

## 🛠️ Tech Stack

**Backend:**
- Flask 3.0+
- pandas, numpy (data processing)
- pandas-ta (technical indicators)
- openai (AI integration)
- supabase-py (database)
- sendgrid/resend (email)

**Frontend:**
- Next.js 14 (App Router)
- TypeScript
- Tailwind CSS
- shadcn/ui (components)
- Framer Motion (animations)
- Recharts (charts)
- Supabase Auth

## 🤝 Contributing

This is a private project. For questions or issues, contact the development team.

## 📄 License

Proprietary - All rights reserved

## 🎯 Strategy: EMA Swing Breakout

SlipStream's first recipe implements a momentum-based swing trading strategy:

1. **Trend**: 10EMA > 20EMA
2. **Big Move**: ≥6% day in last 3-15 sessions
3. **Consolidation**: 3-15 days with volume dry-up
4. **Entry**: Breakout on ≥1.5× average volume (30-DTE ATM calls)
5. **Exit**: First close below both 10EMA and 20EMA

AI assists with ranking, explanations, and daily context—but the rules decide.

---

**Built with ❤️ for disciplined traders**
