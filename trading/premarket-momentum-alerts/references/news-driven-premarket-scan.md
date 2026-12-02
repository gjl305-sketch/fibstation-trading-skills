# News-Driven Premarket Scan Pattern

> Session: 2026-07-06 04:53 CT — confirmed working pattern.
> Situation: Alpaca free tier has stale Friday close data at 5:52 AM ET. TradingView screener may return empty before 7-8 AM ET.
> Solution: Use Benzinga news articles via Alpaca `get_news` as the primary premarket data source.

## Why This Works

Alpaca's `get_news` endpoint pulls from Benzinga's real-time news feed — including the **daily premarket mover roundup** article published around 8:45-9:30 AM ET with the headline format:

> "Stock Market Today: S&P 500, Dow Jones Futures Gain [Date] — Intel, SanDisk, Tesla, Ford In Focus"

This article explicitly lists:
- SPY / QQQ premarket prices with % moves
- Individual stock premarket % moves (+5.10%, +3.46%, etc.)
- Catalyst explanations for each mover
- Economic data calendar for the day

## When to Use

| Condition | Use News-Driven? | Why |
|-----------|-----------------|-----|
| Alpaca snapshots show yesterday's timestamps | **Yes** — primary source | Free tier has no live premarket data |
| TradingView returns empty (before 7 AM ET) | **Yes** — falls through | Benzinga premarket roundup has live % moves |
| Market is open (9:30 AM+) | **No** — use TradingView | TV is faster and more comprehensive |
| Sunday/overnight (weekend) | **Maybe** — check timestamps | News articles with today's date may not exist |

## Scan Sequence

### Step 1: Check Market Clock
`get_clock()` — confirms market is closed, premarket hours (4-9:30 AM ET)

### Step 2: Get News (Targeted Multi-Symbol)
Request a BROAD set of scan symbols plus SPY/QQQ for market-level context:
```
get_news(symbols="SPY,QQQ,IWM,TSLA,NVDA,AAPL,AMD,PLTR,SOFI,HOOD,COIN,MARA,SNDK,INTC",
         limit=5, sort="desc")
```

### Step 3: Parse the Premarket Mover Article
The article with today's date contains a "Stocks In Focus" section with explicit premarket %:
- "SYM shares rose X.XX% in premarket"
- "SPY was up X.XX% at $XXX.XX"
- "QQQ advanced by X.XX% to $XXX.XX"

### Step 4: Compute Entry/Stop/Target
- Entry = Friday close x (1 + premarket_change_pct/100)
- Stop = Entry x 0.94 (6% hard stop)
- Target = Entry x 1.05 (5% target)

### Step 5: Score Setups
Score on: % move (0-40 pts), catalyst quality (0-30 pts), Friday volume context (0-30 pts)

## Verification
Only use articles with today's date in `created_at`. Cross-reference SPY/QQQ prices from the article with futures for sanity check.

## Limitations
- Only covers stocks Benzinga editors chose — not comprehensive
- % ranges are approximate, not decimal-precise
- No float or live volume data — need separate calls
- Only works Mon-Fri morning

## Confirmed Working Example (2026-07-06)
At 4:53 AM CT, `get_news(symbols="NVDA,TSLA,PLTR,SOFI,HOOD,AMD", limit=5)` returned 5 articles including the premarket roundup. Extracted: SNDK +5.10%, INTC +3.46%, TSLA +1.29%, SPY $748.36 (+0.48%), QQQ $720.60 (+1.12%). 3 quality setups scored and delivered to Telegram.
