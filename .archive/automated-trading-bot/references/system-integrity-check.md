# System Integrity Check

Full system check across all trading infrastructure subsystems. Run on session start or when user asks "check everything" / "system status."

## Parallel Check Commands (fire all at once)

### 1. Alpaca Trading Account
```
mcp_alpaca_get_account_info       → status, equity, buying power, blocks
mcp_alpaca_get_clock              → market open/close, next session
mcp_alpaca_get_all_positions      → open positions, P&L, unrealized
mcp_alpaca_get_orders(status=open) → stale stops, scale-outs, blocking orders
```
Key: account status must be ACTIVE, no trading_blocked, no transfers_blocked.
Flag stale GTC orders (created >48h ago, unfilled, far from current price).

### 2. Telegram Bot
```
curl "https://api.telegram.org/bot<TOKEN>/getMe" → bot name, username, status
```
Check .env for TELEGRAM_BOT_TOKEN and TELEGRAM_HOME_CHANNEL.
Key: `ok: true` means bot is live and responsive.

### 3. Hermes Gateway
```
tasklist | grep -i "hermes\|node"  → processes running
cat <config>.yaml | grep telegram  → config present
```
Key: multiple Hermes.exe + node.exe processes = gateway is up.

### 4. moomoo OpenD
```powershell
# Process running?
tasklist | grep -i moomoo
# Port listening?
Get-NetTCPConnection -LocalPort 11111
# SDK connection test (Python):
import moomoo; ctx = moomoo.OpenQuoteContext(host='127.0.0.1', port=11111); ctx.close()
```
Key: moomoo.exe (GUI) + moomoo_OpenD.exe (API) are SEPARATE processes.
Port 11111 must show Listen state. curl won't work — TCP protocol.

### 5. Cron Jobs (Trading Bots)
```
cronjob action=list → all jobs, enabled/disabled, last_status, last_delivery_error
```
Key metrics:
- Count enabled vs disabled
- Any with `last_delivery_error: "platform 'telegram' not configured/enabled"` → delivery path broken
- Any with `last_status: "error"` but `enabled: true` → active job is failing
- Any with `last_run_at: null` and `enabled: true` → job never executed (likely missing script field)

### 6. Ruflo System
```
mcp_ruflo_system_health → overall score, component status
```
Key: overall score 100 = healthy. Check memory, config, mcp, disk, network.

## Report Format

```
SUBSYSTEM        STATUS    DETAILS
───────────────  ────────  ──────────────────────────
Alpaca Account   ✅/⚠️/❌  status, equity, positions count
Telegram Bot     ✅/❌     bot name, responsive
Hermes Gateway   ✅/❌     process count
moomoo OpenD     ✅/❌     port binding, SDK connection
Cron Jobs        ✅/⚠️/❌  N enabled / M total, N with errors
Ruflo            ✅/⚠️     health score
```

Flag issues as:
- 🔴 CRITICAL = blocks trading or data
- 🟡 WARNING = degraded but functional
- 🟢 OPERATIONAL = working correctly
