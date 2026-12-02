# TDD Trading Bot Patterns — Session 2026-06-26

## Overview
This session established a TDD (Test-Driven Development) pattern for verifying trading bot logic, specifically the Ross Scalper momentum strategy.

## Key Patterns

### 1. Test File Structure
- Location: `scripts/test_<bot_name>.py`
- Self-contained: no external test framework dependencies
- Runs with: `python3 test_<bot_name>.py`
- Exit code 0 = all pass, non-zero = failures

### 2. Ross Scalper Test Coverage (21 tests)

| Category | Tests | What It Verifies |
|----------|-------|------------------|
| Config validation | 1 | All constants match user spec |
| Position sizing | 3 | 10% equity, min 1 share, high price |
| Strength ranking | 3 | gap_pct*0.4 + rel_vol*0.3 + dollar_vol*0.3 |
| Momentum stall detection | 5 | Bars guard, 3+ red candles, volume shrink, MACD, RSI |
| Entry/re-entry logic | 4 | Skip held, cooldown, expired cooldown |
| Stop calculations | 2 | Hard stop 6%, trailing 3% |
| Trading limits | 2 | Under/at max positions |
| Re-entry cooldown | 2 | Blocks <60s, allows after |

### 3. Critical Test Data Requirements

**Momentum Stall Detection** requires 30+ bars minimum:
```python
# WRONG - only 29 bars
prices = [100]*25 + [105, 104, 103, 102]

# CORRECT - 30+ bars
prices = [100]*25 + [105, 104, 103, 102, 101]  # 30 bars
```

**Volume Shrink Test** needs proper volume distribution:
```python
# Entry volume = first 3 bars avg
volumes = [10000]*3 + [10000]*27 + [4000]*5  # 35 bars, last 5 = 40% of entry
```

### 4. Dashboard v3 Test Pattern (11 tests)

Updated tests to match actual API endpoints:
- `moomoo_paper` and `moomoo_live` (not `moomoo`)
- `/api/portfolios` returns composite with split platforms
- `/api/agents` has separate moomoo-paper/moomoo-live entries
- No `/api/moomoo/orders`orders` endpoint exists

### 5. Verification Script Pattern

Ad-hoc verification using temp scripts:
```python
import tempfile
import subprocess

with tempfile.NamedTemporaryFile(mode='w', prefix='hermes-verify-', suffix='.py', delete=False) as f:
    f.write(verification_script)
    script_path = f.name

result = subprocess.run(['python3', script_path], capture_output=True, text=True)
os.unlink(script_path)
```

Run after every file change to confirm tests still pass.

### 6. Headroom Proxy Config Fix

**Critical**: `config.yaml` must have `model.base_url: http://localhost:8787/v1`

If it points to `https://openrouter.ai/api/v1` directly:
- Proxy runs healthy (health check passes)
- Stats show 0 compressions
- **Zero savings** — proxy completely bypassed

**Verification**:
```bash
curl -s http://localhost:8787/stats | jq '.summary.compression.requests_compressed'
# Must be > 0 after any LLM call
```

### 7. Cron Job Verification

Always force-run new cron jobs:
```bash
cronjob action=run job_id=<id>
# Check: last_status="ok", last_delivery_error=null
```

### 8. Files Created This Session

| File | Purpose |
|------|---------|
| `test_ross_scalper.py` | 21 TDD tests for Ross Scalper logic |
| `test_dashboard.py` | 11 TDD tests (updated for v3 API) |
| `headroom-savings-report.py` | 4x daily Telegram reports |
| `headroom-savings-report` cron | Scheduled 0 */6 * * * |

## Verification Checklist

After any trading bot change:
- [ ] Run `python3 test_<bot>.py` — all pass
- [ ] Run `python3 test_dashboard.py --port 8767` — all pass
- [ ] Verify config.yaml routes through Headroom
- [ ] Force-run affected cron jobs
- [ ] Check Telegram delivery