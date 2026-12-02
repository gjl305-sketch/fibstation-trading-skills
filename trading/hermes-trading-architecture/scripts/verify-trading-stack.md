# Verification Script: Trading Stack Health Check

## Usage
```bash
python scripts/verify-trading-stack.py
```

## What It Checks
1. **Headroom Proxy (8787)** — Healthy status, ready flag, version
2. **Moomoo OpenD (11111)** — TCP port listening
3. **Dashboard v3 (8767)** — HTTP 200 response
4. **Dashboard Agents API** — `/api/agents` returns all 4 agents
5. **Profile Configs** — All 3 trading profiles have Headroom + Ruflo
6. **SOUL.md Sync Policy** — All 4 SOUL.md files contain "Agent State Synchronization Policy"

## Expected Output
```
✅ PASS  Headroom Proxy (8787)
✅ PASS  Moomoo OpenD (11111)
✅ PASS  Dashboard v3 (8767)
✅ PASS  Dashboard Agents API
✅ PASS  Profile Configs
✅ PASS  SOUL.md Sync Policy

All checks passed
```

## Integration
Run after:
- Profile config changes
- Gateway restart
- New agent deployment
- Cron job modifications