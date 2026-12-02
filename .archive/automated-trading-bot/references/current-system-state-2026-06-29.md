# Current System State (2026-06-29)

## Active Architecture

The old "3 Systems, 3 Accounts" model is outdated. Current state:

### Local Agent (System 1 — Primary)
- **Profile**: `cloudforge` (active scheduler, 31/31 cron jobs enabled)
- **Default profile**: 2/33 enabled (intentional duplicates disabled)
- **Account**: PA3KYCQ9AO80 (Alpaca paper, ~$104K equity, 4x margin, shorting enabled)
- **Execution**: Ross Scalper → Moomoo L2 confirm → Alpaca fill → decision_log.jsonl
- **28 cron jobs**: All equity-focused gap/momentum/options scanners + position monitors

### Crypto Status
- **All crypto scanner/execution jobs deleted 2026-06-24**
- Existing positions (AAVE, LINK, SOL, UNI) hold passively — no active management
- Crypto profiles exist but have 0 cron jobs

### Infrastructure
- **Moomoo OpenD**: Port 11111, shared for L2 confirmation
- **Headroom Proxy**: Port 8787, 60-95% compression via OpenRouter bypass
- **Dashboard v3**: Port 8767 (Alpaca / Moomoo Paper / Moomoo Live toggle)
- **Ruflo Daemon**: Port 3000, MCP tools profile-scoped (hermes-trading/cloudforge only)
- **Active Scheduler**: cloudforge profile

### What's NOT active
- Cloudflare Worker dashboard (System 2) — not running
- JProfit Quantum Nexus (System 3) — legacy, not deployed
- Crypto trading bots — scripts exist on disk but no cron jobs execute them
