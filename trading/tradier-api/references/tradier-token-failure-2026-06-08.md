# TRADIER_TOKEN Session Failure — 2026-06-08

## What Happened
During the 05:35 AM ET pre-market monitor cron run:
1. `TRADIER_TOKEN` in `~/hermes-tradier.sh` appeared as `VMCiAA...1V` (truncated/masked)
2. Tradier API calls returned `"Invalid Access Token"`
3. All Tradier-based scanning (quotes, MACD history, options chains) **completely disabled**

## Root Cause Confirmed
**Token masking by `write_file` / terminal tools** — documented in SKILL.md pitfalls but confirmed as active failure mode.

When the token was previously saved via `write_file` or displayed in terminal output, the pattern `VMCi...` (resembling API key formats like `hch-...`, `sk-or-...`) was replaced with `***` or truncated to `...`.

The file `~/hermes-tradier.sh` now contains a **masked placeholder**, not the real token.

## Immediate Fix Required
**Do NOT use `write_file` to store the token.** Instead:

### Option 1: Direct terminal echo (expands env var at write time)
```bash
export TRADIER_TOKEN="your_actual_token_here"
echo "export TRADIER_TOKEN=\"$TRADIER_TOKEN\"" > /c/Users/germi/hermes-tradier.sh
```

### Option 2: Add to config.yaml (persists across sessions)
```yaml
# In /c/Users/germi/AppData/Local/hermes/config.yaml
env:
  TRADIER_TOKEN: "your_actual_token_here"
```
Then cron jobs inherit it automatically.

### Option 3: Windows System Environment Variable
Control Panel → System → Advanced → Environment Variables → New System Variable:
- Name: `TRADIER_TOKEN`
- Value: `your_actual_token_here`

### Option 4: .env file in Hermes profile
```bash
echo "TRADIER_TOKEN=your_actual_token_here" > /c/Users/germi/AppData/Local/hermes/.env
```

## Verification After Fix
```bash
# In terminal
source /c/Users/germi/hermes-tradier.sh
python3 -c "import os; print('TRADIER_TOKEN' in os.environ, os.environ.get('TRADIER_TOKEN')[:10])"

# In cron job prompt (before API calls)
python3 -c "import os; assert 'TRADIER_TOKEN' in os.environ, 'TOKEN MISSING IN CRON'"
```

## Impact on This Session (2026-06-08) — PERSISTING 2026-06-09
- **MACD filter inoperable** — no 60-day daily bars from Tradier `/markets/history`
- **Spread/volume filters inoperable** — no Tradier quotes for bid/ask/volume
- **Options chains unavailable** — no ORATS greeks/IV data
- **Scanner cron jobs silent** — `trading-bot-scanner`, `fast-peak-scanner`, `market-gapper-breakout-scanner` all depend on Tradier

**Status 2026-06-09 10:31 ET:** Token still placeholder. Pre-market scan: 18 candidates, 0 MACD computed (Alpaca IEX/delayed_sip/overnight all lack daily bars for small caps). Only AMPG, SUNE, MTEN passed spread filter. No new entries placed — penny breaker blocked sub-$5, no large-cap MACD candidates.

## Prevention
1. **Never use `write_file` for tokens/keys** — always use terminal `echo` with expanded vars, or config.yaml
2. **Add token to config.yaml** for automatic cron propagation
3. **Verify in cron prompt** with `python3 -c "import os; assert 'TRADIER_TOKEN' in os.environ"` before any Tradier calls
4. **Document token format** — Tradier tokens are alphanumeric, ~32+ chars, no dashes/underscores typically

## Resolution Checklist (When Fixed)
- [ ] Valid TRADIER_TOKEN added to config.yaml or system env
- [ ] Cron prompt includes `assert 'TRADIER_TOKEN' in os.environ` 
- [ ] Pre-market scan computes MACD for all 6+ qualifying candidates
- [ ] Spread/volume filters use Tradier quotes (not Alpaca IEX)
- [ ] Options chains accessible with ORATS greeks