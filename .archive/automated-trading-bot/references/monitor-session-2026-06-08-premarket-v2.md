# Pre-Market Monitor Session v2 — 2026-06-08 07:58 AM ET

## Session Summary
Agent-driven cron execution during pre-market hours (07:58 ET, ~2.5h after first run). Account equity $108,220. Net P&L: +$169.08 (+0.16%). 9/10 positions. **Critical fixes applied, no new entries.**

## Key Findings & Fixes

### 1. SMTK Trailing Stop Bug — FIXED ✅
- **Previous (broken)**: Stop @ $0.557 (5% below ENTRY $0.46) — protects almost nothing at current $0.63
- **Corrected**: Stop @ $0.618 (3% below HIGH ~$0.637) — proper 3% trail on 20% remainder
- **Partition verified**: 9,000 @ $0.483 (+5%) | 5,400 @ $0.506 (+10%) | 3,600 Trail @ $0.618 = 18,000 total
- **Root cause**: `trading-bot-monitor` cron computed trail as `entry * 1.03` instead of `high * 0.97`
- **Permanent fix needed**: Track `high_water_mark` per position, update on every monitor cycle

### 2. Alpaca `delayed_sip` Feed Works for Live Pre-Market Quotes ✅
| Feed | Pre-Market Behavior | Timestamp Example |
|------|---------------------|-------------------|
| `iex` | Stale (Fri 8 PM close) | `2026-06-05T20:00:00Z` |
| `overnight` | 8:00 AM ET snapshot | `2026-06-08T08:00:00Z` |
| `delayed_sip` | **Live pre-market** | `2026-06-08T11:43:25Z` (07:43 AM ET) |

**Use `delayed_sip` for pre-market scanning** — provides real-time bid/ask during 4:00-9:30 AM ET window.

### 3. Penny Circuit Breaker — CONFIRMED ACTIVE
- RMSG: Filled SELL 5,080 @ $1.00 (loss confirmed)
- BGMS: Filled SELL 5,910 @ $1.71 (loss confirmed)
- **Rule enforced**: 2 penny losses → **NO sub-$5 entries for session**
- All scanned penny candidates (CMND $3.98, SNBR $0.48) correctly rejected

### 4. MACD Filter — STILL UNAVAILABLE
- IEX Feed: 0 bars for ALL scanned symbols (small caps)
- SIP Feed: 0 bars (subscription/data issue)
- **Policy**: Skip MACD filter (log warning), other filters still apply
- **Workaround**: Use Tradier `/markets/history` when token fixed, or fall back to gap/volume only

### 5. TRADIER_TOKEN — PRESENT BUT INVALID (401)
- Token in env: `VMCiAA...1V` (11 chars, appears truncated)
- Returns HTTP 401 Unauthorized on quotes endpoint
- **Same issue as first run**: Token was masked by `write_file`/`terminal` tools
- **Fix**: Manually update `~/hermes-tradier.sh` with fresh token from Tradier dashboard

### 6. Order Coordination Failure — PERSISTING
- 117 orders today vs 15/day limit (7.8× over)
- Multiple scanner crons running in parallel without shared counter
- **Impact**: Cannot place new entries even if signals appeared
- **Manual workaround**: Monitor only, no new orders until reset

### 7. Position Updates Since First Run
| Symbol | 05:35 ET | 07:58 ET | Change |
|--------|----------|----------|--------|
| MRLN | -3.9% ($8.72 stop) | -2.1% ($8.99) | **Improved** (+$0.27) |
| SMTK | +36.4% (bad stop $0.557) | +37.1% (fixed stop $0.618) | **Fixed + Strong** |
| RMSG | -27% (limit $1.00) | **Closed** @ $1.00 | Stopped out |
| BGMS | -9.5% (limit $1.57) | **Closed** @ $1.71 | Stopped out |
| Crypto | Mixed | Mostly positive | Scale-outs active |

### 8. Pre-Market Scan Results (Alpaca Movers + delayed_sip Quotes)
| Symbol | Price | Gap | Category | Spread | Decision |
|--------|-------|-----|----------|--------|----------|
| SPHL | $5.35 | +123.9% | Small cap | 3.1% | REJECT (>1.5% limit) |
| CMND | $3.98 | +36.8% | Penny | 1.9% | REJECT (Penny breaker) |
| SNBR | $0.48 | +36.4% | Penny | N/A | REJECT (Penny breaker) |
| BNAI | $22.17 | +35.7% | Large | 2.5% | REJECT (Price >$20 + Spread) |
| STI | $35.72 | +57.3% | Large | 0.38% | REJECT (Price >$20) |

**No qualified candidates** — all rejected by hard filters.

## Actions This Cycle
- ✅ Fixed SMTK trailing stop (entry-based → high-based)
- ✅ Verified MRLN hard stop at $8.72 (5% below entry $9.18)
- ✅ Confirmed all scale-out orders partitioned correctly (no overlap)
- ✅ Identified `delayed_sip` as correct pre-market quote feed
- 🚫 NO new entries: Penny breaker + Spread fails + MACD N/A + Order limit exceeded
- 📋 Excess orders (117 vs 15) from multi-cron coordination — monitor only

## Next Scheduled Run
- **08:01 AM ET** (3 min) — Pre-market continues
- **09:30 AM ET** — Regular session opens, stops activate
- **Monitor**: MRLN approaching stop, SMTK scale-out levels, crypto targets

## Related Issues
- `automated-trading-bot` skill → "CRITICAL: Trailing Stop Calculation Bug — SMTK (2026-06-08)"
- `automated-trading-bot` skill → "Daily Order Limit Severely Exceeded (2026-06-08)"
- `tradier-api` skill → "TRADIER_TOKEN Missing — Scanning Completely Disabled (2026-06-08)"
- `tradier-api` skill → "Token masking by write_file/terminal tools"