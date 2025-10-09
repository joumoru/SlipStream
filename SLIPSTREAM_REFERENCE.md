# SlipStream - AI-Assisted Swing Trading System
## Reference Document v1.0

---

## 🎯 MISSION STATEMENT
SlipStream is an AI-in-the-loop swing options trading system that uses receipies.we are starting with the ema swing recepe as a proof of context. 

**Core Principle**: AI explains and assists; mechanical rules decide.

---

## 📋 SYSTEM OVERVIEW

### What SlipStream Does
1. **Monthly Screening** (1st business week): Scan liquid growth stocks, exclude earnings-month tickers, pick Top 3 matching the setup
2. **Entry Tracking**: Log 30-DTE near-ATM call purchases when breakout occurs
3. **Daily Monitoring**: Check positions after close, flag SELL or HOLD based on EMA rule, provide AI context

### What SlipStream Does NOT Do
- Override mechanical trading rules with AI opinions
- Make buy/sell decisions based on news or sentiment
- Trade automatically (user executes all trades)
- Predict price movements or provide financial advice

---

## 🎲 THE STRATEGY (User's Method)

### EMA Swing Breakout Recipe Requirements

**Core Philosophy**: Catch clean momentum moves in established uptrends. Don't try to catch the very low or very high—hold the middle.

**Setup Identification**:
1. **Clean Uptrend**: 10 EMA above 20 EMA (non-negotiable)
2. **Pattern**: Big move up → consolidation/pullback → setup for next big move
3. **Volume Behavior**: During consolidation, volume must be dying out (dry-up)
4. **Volatility Profile**: Target stocks with Average Daily Range (ADR) over 6-7%

**Entry Criteria**:
- Enter on the **high volume breakout day** during consolidation
- Volume confirmation: ≥1.4-1.5× the 20-day average
- Stock breaks above pivot (consolidation high) on this volume spike

**Exit Rule** (Mechanical, No Exceptions):
- Exit when price pulls back below **BOTH** 10 EMA **AND** 20 EMA
- Sell at next market open, no questions asked
- Not trying to catch the bounce—respect the rule

**Trading Approach**:
- Swing trading mindset (hold 5-30 days typical)
- Let winners run while trend intact
- Accept that we miss the exact low and exact high

### Instrument
- **30-DTE near-ATM call options** on the underlying stock

### Universe
- Growth stocks: Market cap > $5B, Average volume > 2M shares
- Liquid options market
- Exclude: Tickers with earnings in current calendar month

---

## 🤖 AI ROLES (How OpenAI is Used)

### Role A: Monthly Picker
**Input**: Structured candidate data (trend metrics, pivot levels, volume ratios, sector context, earnings calendar)  
**Output**: Exactly 3 ranked tickers with:
- Pivot/breakout level
- 3-5 bullet rationale (human-readable)
- Risk considerations
**Purpose**: Create watchlist with clear reasoning

### Role B: Daily Monitor
**Input**: Yesterday's close, EMA10, EMA20, 5-day trend, open positions  
**Output**: HOLD or EXIT_RULE status + one-line explanation  
**Purpose**: Confirm rule compliance and provide position status

### Role C: Narrative Summarizer
**Input**: Headlines (2-4 per ticker), VIX level/delta, sector ETF moves, SPY change  
**Output**: ≤120-word context note (no drama, no FOMO)  
**Purpose**: Add color and context without overriding rules

---

## 📊 DATA REQUIREMENTS

### Market Data
- **Daily OHLCV**: For EMA calculations, volume analysis, pattern detection
- **Intraday data** (optional): For real-time pivot approach monitoring
- **Historical depth**: Minimum 60 days for EMA and pattern detection

### Fundamental Data
- **Earnings calendar**: To exclude tickers with reports in current month
- **Market cap & average volume**: For universe filtering

### Sentiment Data
- **News headlines**: Company-specific and sector news
- **VIX**: Market stress regime indicator
- **Sector ETFs**: Performance context (SOXX/SMH for semis, XLK for tech, etc.)
- **Optional**: Put/call ratio, breadth indicators, high-beta index

### Data Refresh Schedule
- **Daily**: OHLCV, news, VIX, sector ETFs (after market close)
- **Weekly**: Earnings calendar updates
- **Monthly**: Universe rebuild (1st business week)

---

## 🔄 WORKFLOWS

### 1. MONTHLY SCREENING (1st Business Week)

#### Step 1: Universe Build
- Filter for: Market cap > $5B, Avg volume > 2M
- Ensure liquid options market

#### Step 2: Technical Screen
- Keep only: 10EMA > 20EMA
- Detect pattern: Big move (≥6% day) → consolidation with volume dry-up
- Calculate pivot (consolidation high)
- **Exclude**: Tickers with earnings in current calendar month

#### Step 3: Ranking
Score candidates on:
1. **Proximity to pivot** (0-2% is sweet spot)
2. **Trend quality** (EMA slopes, % above 20EMA)
3. **Consolidation quality** (3-15 days, dry-up ratio)
4. **Volatility fit** (ADR ~6-7%, no untradeable gaps)
5. **Sector tailwind** (sector outperformance vs market)

#### Step 4: AI Selection
- Send top candidates to Monthly Picker AI
- Receive Top 3 with rationales and risk notes

#### Step 5: Notify User
- Deliver "Top 3 Watchlist" via dashboard + notification
- Include: Ticker, pivot level, rationale bullets, what to wait for

**Sample Output**:
```
Top 3 for October
• ARM — Pivot 168.3; 10>20; tight coil; volume dry-up suggests energy for breakout.
• NVDA — Near prior swing high; strong slope; wait for ≥1.5× avg volume.
• COHR — Pivot 115.3; constructive base above 20EMA; ADR fits.
*Earnings in Oct excluded.*
Plan: Buy 30-DTE ATM only on breakout with heavy volume. Exit on first daily close < 10 & 20 EMA.
```

---

### 2. ENTRY WORKFLOW (User-Initiated)

#### When to Enter
- Watchlist ticker breaks pivot on heavy volume (≥1.4-1.5× 20-day avg)
- User manually buys 30-DTE near-ATM call

#### User Action
- Log contract details in system:
  - Ticker
  - Strike price
  - Expiration date
  - Entry price
  - Number of contracts
  - Entry date/time

#### System Response
- Switch ticker to "Monitored" status
- Activate daily exit rule checks
- Send confirmation message

**Sample Confirmation**:
```
Entered: ARM 30-DTE Calls
Underlying broke 168.3 on heavy volume (≈1.7× 20-day). Trend: 10>20 EMA.
Rule now active: Hold while daily close stays above both EMAs. Sell next open after first close below both.
(Context) Semi ETF +0.6%, VIX −0.4; tone supportive.
```

---

### 3. DAILY MONITORING (After Market Close)

#### Pass A: Hard Rule Check (Decisive)
```python
if close < EMA10 AND close < EMA20:
    status = "EXIT_RULE"
else:
    status = "HOLD"
```

#### Pass B: Context Generation (Advisory)
Gather:
- 2 recent headlines per ticker
- VIX level and day-over-day change
- Sector ETF performance
- SPY day change

Generate ≤120-word context note

#### VIX Regime Guide
- **< 14**: Calm / supportive environment
- **14-20**: Neutral / normal chop
- **> 20**: Risk-off / faster whipsaws likely

#### Notification Delivery
Send via configured channels (SMS/Email/Slack)

**HOLD Message Template**:
```
HOLD (Rule OK) — Close is 1.2% above EMA10 and 2.6% above EMA20. Trend intact.
Context: VIX 15.3 (−0.6 d/d), sector ETF +0.9%. Headlines: Supplier capacity expansion; Buy-rating reiteration.
Next: Keep holding unless we print a daily close below both EMAs.
```

**EXIT Message Template**:
```
EXIT RULE TRIGGERED — Today's close fell below EMA10 & EMA20.
Action: Sell next open per plan (no attempt to catch a bounce).
Context: VIX +2.4 to 21.1; sector −1.7%. Headlines: Mixed channel checks; guidance chatter.
Note: Rule has priority over narrative.
```

---

## 🖥️ DASHBOARD COMPONENTS

### Top-3 Picks Section
- Current month's watchlist
- For each ticker:
  - Pivot level (visual line on chart)
  - Rationale bullets
  - Risk considerations
  - Mini chart: Price + EMA10 + EMA20 + pivot line
  - Distance to pivot (%)

### Open Positions Section
- Logged option contracts with details
- Real-time underlying price vs EMAs
- **Rule Status pill**: HOLD / EXIT_RULE
- Latest AI context note
- Unrealized P&L (if real-time pricing available)

### Alerts & History
- Chronological list of all HOLD/EXIT messages
- News sentiment summaries
- Timeline view per position

### Reports
- **Monthly Strategy Report**:
  - Top-3 picks with timestamps
  - Which triggered entry, which didn't
  - Rule-based exits with dates
  - Option P&L from logged fills
  - Underlying performance context
  - Rule adherence score (target: 100%)
  
- **Trade Card** (per position):
  - Entry thesis (AI summary)
  - Pivot and EMA distances at entry
  - Exit reason (rule vs manual)
  - News & sentiment timeline
  - Final P&L

### Settings
- **Notification Channels**: SMS/Email/Slack toggle and config
- **Markets**: Include/exclude specific sectors or tickers
- **Thresholds**:
  - Volume multiplier (1.4× vs 1.5×)
  - Consolidation window (3-12 vs 3-15 days)
  - Big move threshold (6% default)
  - Distance to pivot sweet spot (0-2% default)
- **Earnings Exclusion**: ON by default (toggle to trade pre-earnings if desired)
- **Universe Filters**: Market cap minimum, volume minimum

---

## 🛡️ EDGE CASES & SAFEGUARDS

### False Breakout
- If price closes back under pivot next day but still above one EMA
- Status remains HOLD until exit rule triggers
- Send cautionary note: "Failed retake of pivot; watch volume"

### Holiday / Half Days
- Monitoring runs on next available close
- Note in message if delayed

### Data Delays
- If feed misses a candle, withhold rule calls
- Send "Data Pending" notification
- Maintain last known status

### Corporate Actions
- Detect splits, mergers, special dividends
- Send one-liner notification
- Adjust charts and EMAs for consistency
- Flag position for user review

### Expired Options
- Track DTE countdown
- Warn at 7 DTE, 3 DTE, 1 DTE
- Auto-archive on expiration date

### Simultaneous Positions
- Support multiple open positions
- Individual rule checks per position
- Consolidated daily summary if >1 position

---

## 📐 RANKING LOGIC DETAILS

### Composite Score Formula
Each candidate receives a score (0-100) based on:

1. **Proximity to Pivot** (30 points)
   - 0-2% below pivot: 30 points
   - 2-5% below: 20 points
   - >5% below: 10 points
   - Already broken: 5 points (late)

2. **Trend Quality** (25 points)
   - EMA10/20 slope (steeper = better)
   - % above 20EMA (cushion)
   - 5-day relative strength vs sector

3. **Consolidation Quality** (20 points)
   - Length: 5-10 days optimal (bell curve scoring)
   - Dry-up ratio: Lower median volume = higher score
   - Tightness: Smaller range = higher score

4. **Volatility Fit** (15 points)
   - ADR in 6-7% range: 15 points
   - ADR 5-6% or 7-8%: 10 points
   - ADR <5% or >8%: 5 points

5. **Sector Tailwind** (10 points)
   - Sector ETF outperforming SPY (5-day): 10 points
   - In-line: 5 points
   - Underperforming: 0 points

**Tie-Breaking**: AI uses qualitative factors (news, institutional activity, cleaner pattern) to resolve close scores.

---

## 📱 NOTIFICATION TEMPLATES

### Monthly Watchlist
```
Your Top 3 for [Month]
• [TICKER1] — Pivot [PRICE]; [KEY METRICS]; [RATIONALE]
• [TICKER2] — Pivot [PRICE]; [KEY METRICS]; [RATIONALE]
• [TICKER3] — Pivot [PRICE]; [KEY METRICS]; [RATIONALE]
*Earnings in [Month] are excluded.*
Plan: Buy 30-DTE ATM only on breakout with heavy volume. Exit on first daily close < 10 & 20 EMA.
```

### Entry Confirmation
```
Entered: [TICKER] 30-DTE Calls
Underlying broke [PIVOT] on heavy volume (≈[X]× 20-day). Trend: 10>20 EMA.
Rule now active: Hold while daily close stays above both EMAs. Sell next open after first close below both.
(Context) [SECTOR] [CHANGE], VIX [LEVEL]; tone [ASSESSMENT].
```

### Daily HOLD
```
HOLD — Trend intact. Close above EMAs (Δ to EMA20: +[X]%). Sector [CHANGE], VIX [CHANGE].
News: [HEADLINE1]; [HEADLINE2]. Stay with the plan.
```

### Daily EXIT
```
SELL (Rule triggered). Close below 10 & 20 EMA. Execute next open.
Context: VIX [LEVEL]; sector [CHANGE]. We follow the rule—no hero mode.
```

### Near Pivot Alert
```
Near Pivot. Price is [X]% below [PIVOT] with [low/moderate] intraday volume. Watch for decisive close through pivot on ≥1.5× avg volume.
```

### Data Pending
```
Data delay from provider—holding last status. No action changes until we confirm today's close.
```

### DTE Warning
```
[TICKER] option expires in [X] days. Review position and plan exit if needed.
```

---

## 🎛️ GOVERNANCE & CONTROL

### Non-Negotiable Rules (Coded in Backend)
- Exit criteria: Close < 10EMA AND < 20EMA
- Earnings exclusion (default ON)
- Volume confirmation for entry
- No AI override of mechanical rules

### User-Adjustable Parameters
- Volume multiplier threshold (1.4-1.5×)
- Consolidation window (3-15 days)
- Big move threshold (6% default)
- Proximity sweet spot (0-2% default)
- Universe filters (market cap, volume)

### AI Boundaries
- AI explains, prioritizes, warns
- AI does NOT make trading decisions
- AI does NOT override exit rules
- AI provides context, not commands

### Audit Trail
- All picks logged with reasoning
- All rule checks logged with data
- All notifications logged with timestamps
- User actions logged (entries, exits, manual overrides)

---

## 🔧 TECHNICAL ARCHITECTURE (Proposed)

### Backend
- **Language**: Python (FastAPI or Flask)
- **Key Libraries**:
  - pandas, numpy: Data manipulation
  - pandas_ta or ta-lib: Technical indicators
  - openai: AI integration
  - requests: API calls
  - schedule or APScheduler: Cron jobs

### Frontend
- **Framework**: React or Next.js
- **Charts**: TradingView widgets or Recharts
- **UI**: Tailwind CSS or Material-UI

### Database
- **Primary**: PostgreSQL (structured data, time series)
- **Alternative**: MongoDB (flexible schema)
- **Cache**: Redis (for real-time data)

### Data Sources
- **Market Data**: Polygon.io, Alpha Vantage, or Finnhub
- **News**: NewsAPI, Benzinga, or Finnhub
- **Earnings**: Earnings Whispers API or Alpha Vantage

### Notifications
- **SMS**: Twilio
- **Email**: SendGrid or AWS SES
- **Slack**: Slack Webhooks

### Hosting
- **Backend**: AWS (EC2/Lambda), GCP, or Railway
- **Frontend**: Vercel, Netlify, or same as backend
- **Database**: Managed service (AWS RDS, Supabase)

### Scheduling
- **Daily monitoring**: Run after market close (4:00 PM ET + 30 min buffer)
- **Monthly screening**: Run 1st business day of month
- **Data refresh**: Nightly for historical data

---

## 📈 SUCCESS METRICS

### System Performance
- **Rule adherence**: 100% (no missed exit signals)
- **Data uptime**: >99.5% (minimal "Data Pending" messages)
- **Notification latency**: <5 minutes after market close
- **Screening accuracy**: All Top-3 picks meet stated criteria

### User Experience
- **Clarity**: User understands every pick and signal
- **Confidence**: User trusts the system to enforce rules
- **Efficiency**: User spends <10 min/day on monitoring

### Trading Outcomes (Informational, Not System Goals)
- Track: Win rate, average hold time, P&L per trade
- Purpose: Validate strategy, not evaluate system
- Note: System success ≠ trading success (strategy-dependent)

---

## 🚀 DEVELOPMENT PHASES

### Phase 1: MVP Core (Weeks 1-2)
- [ ] Data pipeline: OHLCV, EMAs, volume
- [ ] Screening engine: Pattern detection, ranking
- [ ] AI integration: Monthly Picker (Top-3)
- [ ] Basic dashboard: Display Top-3 with charts
- [ ] Manual position logging

### Phase 2: Daily Monitoring (Weeks 3-4)
- [ ] Daily rule checker (close vs EMAs)
- [ ] AI integration: Daily Monitor & Narrative Summarizer
- [ ] Notification system: Email (start simple)
- [ ] Dashboard: Open positions section
- [ ] Alerts history

### Phase 3: Polish & Expand (Weeks 5-6)
- [ ] SMS and Slack notifications
- [ ] Earnings calendar integration
- [ ] News feed integration
- [ ] VIX and sector ETF tracking
- [ ] Settings panel
- [ ] Monthly reports

### Phase 4: Production Ready (Weeks 7-8)
- [ ] Error handling and edge cases
- [ ] Data delay safeguards
- [ ] Corporate actions detection
- [ ] Performance optimization
- [ ] User authentication
- [ ] Deployment and monitoring

---

## 📚 KEY TERMINOLOGY

- **Pivot**: The high of the consolidation range; breakout level
- **Lid**: The high from the big move day; consolidation ceiling
- **Dry-up**: Volume contraction during consolidation
- **Breakout**: Close above pivot on heavy volume (≥1.4-1.5× avg)
- **Exit Rule**: First daily close < 10EMA AND < 20EMA
- **30-DTE**: 30 days to expiration (option timeframe)
- **ATM**: At-the-money (strike ≈ current stock price)
- **ADR**: Average Daily Range (volatility measure)
- **EMA**: Exponential Moving Average
- **VIX**: CBOE Volatility Index (market fear gauge)

---

## ⚠️ DISCLAIMERS

1. **Not Financial Advice**: SlipStream is a tool for executing a user-defined strategy. It does not provide investment advice.

2. **No Guarantees**: Past performance does not guarantee future results. Options trading involves substantial risk.

3. **User Responsibility**: All trading decisions and executions are the user's responsibility. The system provides information and alerts only.

4. **Data Accuracy**: While we strive for accurate data, delays or errors may occur. Users should verify critical information.

5. **Rule Compliance**: The system enforces rules as coded, but users must execute trades. Slippage, gaps, and market conditions may affect actual results.

---

## 📞 SUPPORT & MAINTENANCE

### Monitoring
- Daily: System health checks, data feed status
- Weekly: Review notification delivery, user feedback
- Monthly: Performance audit, strategy report review

### Updates
- Data source changes
- AI model improvements (prompt refinement)
- New features (user-requested)
- Bug fixes and optimizations

### User Support
- Documentation and FAQs
- Email support for technical issues
- Strategy questions (refer to this document)

---

**Document Version**: 1.0  
**Last Updated**: October 5, 2025  
**Next Review**: After Phase 1 completion

---

*This reference document is the single source of truth for SlipStream's design, logic, and behavior. All code, prompts, and user communications should align with the principles and specifications outlined here.*
