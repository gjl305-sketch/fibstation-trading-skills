---
name: multi-account-paper-trading
description: "Multi-account paper trading: shared intel, isolated state."
tags: [trading, paper-trading, multi-account, cross-validation]
version: 1.0.0
author: Hermes
created: 2026-08-07
---

# Multi-Account Paper Trading

Decoupled paper trading architecture that runs independently from Hermes gateway. Shared intelligence layer feeds 3 isolated accounts with different position sizing strategies. Overseer aggregates performance and sends Telegram alerts.

## Architecture

### Shared Intelligence Layer (`trading/shared/`)
- **scanner.py**: Top-10 daily gainers from Moomoo + TradingView fallback + historical baseline cross-validation
- **market_data.py**: Price ladder (Moomoo REALTIME → Alpaca Live → Finnhub → Alpha Vantage → yfinance)
- **trade_logic.py**: Core strategy rules (top-5 rotation, 10% trailing stop, ghost chase detection)
- **account_ws.py**: WebSocket for account events (fills, order updates, agent wake)
- **notifier.py**: Telegram alerts with confidence metadata
- **decision_log.py**: Universal summary logs

### Isolated Account State (`trading/accounts/acct1|acct2|moomoo/`)
- **daemon.py**: Account-specific trading loop (pre-market, regular hours, after-hours)
- **.env**: Account-specific credentials (Alpaca PAPER or Moomoo OpenD config)
- **state.json**: Position tracking (isolated per account)
- **logs/decision_log.jsonl**: Account-specific decision log

**Account types differ by broker:**
- **acct1** + **acct2**: Alpaca PAPER (REST API, `paper-api.alpaca.markets`)
- **moomoo**: Moomoo PAPER via OpenD gateway on `localhost:11111` (futu SDK)

### Overseer (`trading/overseer.py`)
- Aggregates performance from all 3 accounts
- Computes win rate, grade (A/B/C/D based on 70%/60%/50% thresholds)
- Sends daily summary at 5:00 PM ET
- Sends weekly review on Monday 6:00 AM ET
- Detects cross-account anomalies (win rate divergence > 30%)

## Key Rules

### Paper Trading Only
- **All 3 accounts use PAPER trading endpoints** (`wss://paper-api.alpaca.markets/stream`)
- **Alpaca Live Data API keys used ONLY for cross-validation** (market_data.py price ladder)
- **NEVER use Alpaca Live keys for order execution**

### Cross-Validation (Mandatory)
- Every price query uses ≥2 sources (primary + fallback)
- Historical baseline cross-references last trading day's close (yfinance/Alpha Vantage)
- Confidence scores: HIGH (sources agree), MEDIUM (minor diff), LOW (only 1 source)
- All data tagged with `freshness` (REALTIME/DELAYED) and `sources_checked`

### Position Sizing by Account
- **Acct1** (Paper-Mod): 10% equity per trade — moderate risk baseline
- **Acct2** (Paper-Con): 5% equity per trade — conservative sizing test
- **Acct3** (Paper-Agg): 15% equity per trade — aggressive sizing test

### Trading Logic
- Watch top-10 daily gainers, buy only current top-5
- 5x relative volume filter minimum
- Prioritize catalysts (biotech, AI, tech news)
- Pre-market leader (#1 gainer before 9:30 AM) = highest conviction
- Rotate out when stock falls out of top-5, buy new entrant
- Ghost chase detection: skip if ≥3 symbols rotated since last scan
- 10% trailing stop (always active, broker-side)
- No fixed profit target — ride winners
- Re-entry: 10% bounce from low + increasing volume + news
- No stop-limit in extended hours (limit only)

## Workflow

### Starting the System
```bash
cd /c/Users/germi/Desktop/trading-system-overhaul-2026-07-23/trading

# Start all daemons for current session
python launcher.py start

# Check status
python launcher.py status

# Stop all daemons
python launcher.py stop
```

### Daemon Lifecycle
- **4:00 AM ET**: Pre-market daemons start (all 3 accounts)
- **9:25 AM ET**: Regular hours daemons start (5 min before market open)
- **4:00 PM ET**: After-hours daemons start
- **8:00 PM ET**: All daemons stop

### Telegram Notifications
- **Universal alerts**: Market open/close, major news, daily summary
- **Account-specific**: Entry/exit confirmations, stop triggers, position updates
- **Performance grades**: Daily at 5:00 PM ET, weekly on Monday 6:00 AM ET

## Environment Variables

### Required (.env)
```bash
# Alpaca paper trading credentials (2 separate Alpaca paper accounts)
ACCT1_API_KEY=your_paper_account_1_api_key
ACCT1_SECRET_KEY=your_paper_account_1_secret_key

ACCT2_API_KEY=your_paper_account_2_api_key
ACCT2_SECRET_KEY=your_paper_account_2_secret_key

# Moomoo account uses OpenD gateway (no API keys needed in .env)
# OpenD must be running on localhost:11111 with the Moomoo desktop app

# Live data API (cross-validation only, NOT for trading)
ALPACA_LIVE_DATA_API_KEY=your_live_data_api_key
ALPACA_LIVE_DATA_SECRET_KEY=your_live_data_secret_key

# Telegram
TELEGRAM_TOKEN=your_telegram_bot_token
TELEGRAM_CHAT_ID=your_telegram_chat_id
```

**Broker differences:**
- **Alpaca accounts** (acct1, acct2): REST API calls, `paper=True` in `account_ws.py`
- **Moomoo account**: Requires OpenD gateway running on port 11111, uses futu SDK
- If OpenD is unavailable, Moomoo account fails gracefully and cascade continues with Alpaca accounts only

## Pitfalls

### Critical: Never Mix Paper and Live Keys
- `broker_api.py` and `account_ws.py` MUST use paper credentials
- `market_data.py` uses live data keys ONLY for price validation
- If you see `paper=False` anywhere, it's wrong — all accounts are paper

### Symbol Prefix Stripping
- TradingView returns `OTC:ETBI`, `AMEX:XYZ` — strip ALL prefixes (NASDAQ:, NYSE:, OTC:, AMEX:)
- Moomoo uses `US.AAPL` format — strip `US.` prefix

### Historical Baseline Failures
- yfinance may fail for OTC/penny stocks — fall back to Alpha Vantage
- Alpha Vantage rate-limits to 5 symbols — batch requests
- If both fail, `prev_close=0` and `gap_pct=0` (log warning)

### Ghost Chase False Positives
- Top-5 rotation is normal — only flag ghost chase if ≥3 symbols rotated
- If ghost chase detected, skip NEW entries but continue monitoring existing positions

### Telegram Rate Limits
- Telegram allows ~30 messages/minute to same chat
- Batch multiple alerts into single message if possible
- Add 1-second delay between messages in loops

### Moomoo OpenD Connection Timeout
- **Problem**: futu SDK has internal retry logic that blocks for 40+ seconds on connection failure
- **Symptom**: `cascade.py` hangs during `_init_daemons()` when Moomoo OpenD is unavailable
- **Solution**: Use thread-based 10-second timeout wrapper in `moomoo_api.connect()`:
  ```python
  import threading
  def connect_with_timeout():
      result = {"connected": False}
      def try_connect():
          # connection logic
          result["connected"] = True
      thread = threading.Thread(target=try_connect, daemon=True)
      thread.start()
      thread.join(timeout=10.0)
      return result["connected"]
  ```
- **Graceful degradation**: If Moomoo fails, log warning and skip account — cascade continues with available accounts

### Cascade Scheduler Initialization
- **Problem**: Missing attributes (`accounts`, `cycle_time`, `scan_interval`) cause `AttributeError` during startup
- **Fix**: Explicitly set these in `CascadeScheduler.__init__()` before calling `_init_daemons()`:
  ```python
  def __init__(self):
      self.accounts = ACCOUNTS
      self.cycle_time = CYCLE_INTERVAL
      self.scan_interval = CYCLE_INTERVAL
      # ... rest of init
      self._init_daemons()
  ```

### Environment Variable Loading Order
- **Problem**: `cascade.py` accesses `os.getenv()` at module level before .env file is loaded
- **Fix**: Load .env file in `cascade.py` before importing modules that need credentials:
  ```python
  # At top of cascade.py, before imports
  from pathlib import Path
  env_path = Path(__file__).parent / ".env"
  if env_path.exists():
      for line in open(env_path):
          if "=" in line and not line.strip().startswith("#"):
              key, value = line.strip().split("=", 1)
              os.environ[key] = value
  ```

## Verification

### Check Daemon Status
```bash
python launcher.py status
# Should show: ✅ acct1: Running, ✅ acct2: Running, ✅ acct3: Running, ✅ overseer: Running
```

### Verify Paper Trading Endpoints
```bash
cd /c/Users/germi/Desktop/trading-system-overhaul-2026-07-23/trading
grep -r "paper=False" accounts/*/daemon.py
# Should return NO matches (all use paper=True)

grep -r "wss://api.alpaca.markets" accounts/*/daemon.py
# Should return NO matches (all use wss://paper-api.alpaca.markets)
```

### Check Cross-Validation
```bash
python3 << 'PYEOF'
from trading.shared.scanner import scan_top_gainers
gainers = scan_top_gainers(limit=3)
for g in gainers:
    print(f"{g['symbol']}: confidence={g.get('confidence')}, sources={g.get('sources_checked')}, gap={g.get('gap_pct', 0):.1f}%")
PYEOF
# All gainers should have confidence=HIGH/MEDIUM, sources_checked=[≥2 sources], gap_pct populated
```

### Verify Telegram Delivery
```bash
# Check recent alerts in Telegram
# Should see: entry/exit confirmations, daily summary at 5:00 PM, weekly review on Monday
```

## Related Skills

- **hermes-trading-architecture**: Hermes-based profile trading (different architecture)
- **automated-trading-bot**: Cron-based trading automation patterns
- **trading-data-validation**: General cross-validation principles
- **premarket-data-source**: Moomoo pre-market rank API usage

## Files

- `trading/shared/scanner.py`: Top-10 gainers + historical cross-validation
- `trading/shared/market_data.py`: Multi-source price ladder
- `trading/shared/trade_logic.py`: Strategy rules (should_enter, should_exit, ghost chase)
- `trading/accounts/acct1/daemon.py`: Paper-Moderate (10% sizing)
- `trading/accounts/acct2/daemon.py`: Paper-Conservative (5% sizing)
- `trading/accounts/acct3/daemon.py`: Paper-Aggressive (15% sizing)
- `trading/overseer.py`: Performance aggregation + Telegram alerts
- `trading/launcher.py`: Master daemon controller (start/stop/status)
- `trading/.env.example`: Environment variable template
- `ARCHITECTURE.md`: Full architecture diagram and data flow
