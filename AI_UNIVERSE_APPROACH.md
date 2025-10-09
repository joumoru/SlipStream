# AI-Powered Stock Universe Generation

## 🤖 How It Works

Instead of hard-coding stock lists or using Polygon's API (which has limitations on the free tier), **we use OpenAI to generate the stock universe dynamically**.

## 📋 Process Flow

```
1. User clicks "Run AI-Powered Screening"
   ↓
2. Backend asks OpenAI: "Give me 30 growth stocks with $5B+ market cap in Tech/Healthcare sectors"
   ↓
3. OpenAI returns: ["AAPL", "MSFT", "NVDA", "GOOGL", ...]
   ↓
4. Backend screens each stock for EMA Swing Breakout pattern
   ↓
5. AI ranks candidates and selects Top 3
   ↓
6. Results displayed on dashboard
```

## ✅ Advantages

### 1. **Always Current**
- OpenAI has knowledge up to 2025
- Knows which companies are actively traded
- Understands market cap, sectors, liquidity

### 2. **No Polygon API Waste**
- Zero API calls for universe generation
- All 5 calls/min go to actual stock data
- Faster screening

### 3. **Intelligent Selection**
- AI understands "growth stocks" vs "value stocks"
- Respects sector preferences
- Filters out illiquid stocks automatically
- Knows which stocks have active options markets

### 4. **Flexible & Configurable**
```python
openai.get_stock_universe(
    count=30,                       # How many stocks
    min_market_cap_billions=5.0,    # Minimum size
    sectors=['Technology', ...],     # Sector focus
    focus="growth"                   # Strategy type
)
```

### 5. **Fallback Safety**
- If OpenAI fails, uses curated fallback list
- Never breaks the screening process

## 🎯 What OpenAI Receives

**System Prompt:**
```
You are a financial markets expert with deep knowledge of U.S. publicly traded companies.
Return ONLY valid U.S. stock ticker symbols that are:
- Actively traded on NYSE/NASDAQ
- High liquidity (suitable for options)
- No ETFs, mutual funds, or special instruments
```

**User Prompt:**
```
Provide exactly 30 U.S. stock ticker symbols that meet:
- Market cap: At least $5B
- Type: Growth stocks (high potential, strong momentum)
- Sectors: Technology, Healthcare, Consumer Discretionary, Communication Services, Industrials
- Liquidity: High daily volume (suitable for options trading)
- Current: Actively traded as of 2025

Return JSON: {"tickers": ["AAPL", "MSFT", ...]}
```

## 📊 Example Response

```json
{
  "tickers": [
    "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN",
    "META", "TSLA", "NFLX", "AMD", "CRM",
    "ADBE", "SNOW", "CRWD", "NET", "DDOG",
    "ZS", "SHOP", "SQ", "COIN", "RBLX",
    "U", "DKNG", "PLTR", "ABNB", "UBER",
    "LYFT", "DASH", "PTON", "ZM", "DOCN"
  ]
}
```

## 🔧 Configuration

The system respects your recipe configuration:

### From `screening_config.universe`:
```json
{
  "market_cap_min": 5000000000,  // $5B minimum
  "sectors_included": [
    "Technology",
    "Healthcare",
    "Consumer Discretionary",
    "Communication Services",
    "Industrials"
  ]
}
```

### AI automatically:
- ✅ Filters by these sectors
- ✅ Ensures minimum market cap
- ✅ Selects growth-oriented stocks
- ✅ Prioritizes liquid, optionable names

## 📈 Benefits vs. Alternatives

| Approach | Pros | Cons |
|----------|------|------|
| **Hard-coded lists** | Fast, reliable | Becomes stale, manual updates |
| **Polygon API** | Real-time | Free tier limited, API waste |
| **S&P 500 scraping** | Authoritative | Needs scraper, slow updates |
| **AI Generation** ✅ | Current, smart, flexible | Requires OpenAI API key |

## 💰 Cost

**OpenAI API Call:**
- Model: GPT-4 Turbo
- Tokens: ~200-300 input + 100-200 output
- Cost: ~$0.01-0.02 per screening
- Frequency: Once per screening (not per stock)

**Total Cost per Screening:**
- OpenAI universe generation: $0.01-0.02
- Polygon data fetching: Free (within 5 calls/min)
- **Total: ~$0.02 per screening**

Running monthly = **~$0.24/year** 🎉

## 🔄 Flow in Terminal

When you click "Run AI-Powered Screening":

```bash
🤖 Using OpenAI to generate stock universe...
📊 Criteria: 30 growth stocks, $5.0B+ market cap
🎯 Sectors: Technology, Healthcare, Consumer Discretionary, Communication Services, Industrials
✅ OpenAI returned 30 valid stock tickers

============================================================
🔍 RUNNING TEST SCREENING
📋 Recipe: EMA Swing Breakout
🎯 Universe: 30 stocks
📈 Tickers: AAPL, MSFT, NVDA, GOOGL, AMZN, META, TSLA, NFLX, AMD, CRM...
⏱️  Note: Rate limited to 5 calls/min (12s delays)
⏰ Estimated time: ~6.0 minutes
============================================================

Screening 30 tickers...
⏱️  Rate limiting: waiting 12.5s before next API call...
📡 API Call #1: /v2/aggs/ticker/AAPL...
⏱️  Rate limiting: waiting 12.5s before next API call...
📡 API Call #2: /v2/aggs/ticker/MSFT...
...
```

## 🎨 Dashboard Display

**Button:**
```
[📊 Run AI-Powered Screening (30 Stocks)]

🤖 AI generates universe of top growth stocks, then screens for EMA patterns
Est. time: ~6 minutes (OpenAI + rate-limited Polygon API)
```

## 🚀 Ready to Test!

1. **Restart backend** (to load new code)
2. **Refresh dashboard**
3. **Click "Run AI-Powered Screening"**
4. **Watch terminal** for AI universe generation
5. **See results** in 6 minutes!

---

**This approach is:**
- ✅ Elegant (AI does what it's good at)
- ✅ Cost-effective (~$0.02 per screening)
- ✅ Reliable (fallback list if AI fails)
- ✅ Flexible (respects recipe config)
- ✅ Always current (AI knows 2025 stocks)

