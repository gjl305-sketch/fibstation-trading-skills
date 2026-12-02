# Alpaca Options Chain Cron Scan — Practical Patterns

## Overview
Reference for the 15-min momentum/volume equity options scan (0-14 DTE) using Alpaca MCP tools. This complements the fractal-based (30-45 DTE) workflow in `fractal-options-prediction` skill.

## Scan Workflow (15-min Cron)

```python
# 1. Get momentum underlyings
movers = mcp_alpaca_get_market_movers(market_type="stocks", top=10)

# 2. Get underlying context
snapshot = mcp_alpaca_get_stock_snapshot(symbols="QQQ,SPY")

# 3. Pull chain for target symbols (0-14 DTE, ATM±5%)
chain = mcp_alpaca_get_option_chain(
    underlying_symbol="QQQ",
    expiration_date_gte="2026-06-06",
    expiration_date_lte="2026-06-20",
    strike_price_gte=680,
    strike_price_lte=730,
    limit=200
)

# 4. Parse double-encoded JSON response
outer = json.loads(raw_response)
inner = json.loads(outer['result'])
snapshots = inner['snapshots']
next_token = inner.get('next_page_token')

# 5. Filter contracts with Greeks (only some have them)
contracts_with_greeks = [c for c in snapshots.values() if 'greeks' in c]

# 6. Filter for delta 0.3-0.5 (calls) / -0.5 to -0.3 (puts), volume > 500, IV > 20%
```

## Key Alpaca API Patterns Discovered

### Double-Encoded JSON Response
The `mcp_alpaca_get_option_chain` returns `{"result": "{\"next_page_token\":\"...\",\"snapshots\":{...}}"}`. Always parse the `result` field as JSON.

### Greeks Availability
- **Chain snapshot**: Greeks (`delta`, `gamma`, `theta`, `vega`, `rho`) and `impliedVolatility` are **NOT included** on indicative feed
- **Snapshot endpoint**: Use `mcp_alpaca_get_option_snapshot` with specific contract symbols to get Greeks/IV
- **Practical workaround**: Chain endpoint returns Greeks for some contracts (observed ~100-200 per page). Filter for those.

### Pagination
- Large chains return `next_page_token` in the inner JSON
- Pass back as `page_token` parameter to fetch remaining contracts
- Typical: 3-4 pages for full QQQ/SPY chain (200 contracts/page)

### Feed Types
- `indicative` — Free, delayed trades, modified quotes, **includes Greeks for some contracts**
- `opra` — Official OPRA feed (requires subscription)

### Snapshot Response Fields (with Greeks)
```json
{
  "symbol": "QQQ260610C00715000",
  "greeks": {"delta": 0.302, "gamma": 0.012, "theta": -2.36, "vega": 0.18, "rho": 0.008},
  "impliedVolatility": 0.5163,
  "dailyBar": {"v": 3115, "c": 5.0, "h": 5.2, "l": 4.8, "o": 5.1},
  "prevDailyBar": {"v": 1200, "c": 4.5},
  "latestQuote": {"ap": 5.1, "bp": 5.0, "as": 10, "bs": 15},
  "latestTrade": {"p": 5.0, "s": 1}
}
```

## Filtering Criteria (Validated 2026-06-05, Updated 2026-06-08)

| Parameter | Target | Rationale |
|-----------|--------|-----------|
| DTE | 0-14 days | Weekly/0DTE momentum plays |
| Delta (calls) | 0.20-0.60 | Balanced directional exposure |
| Delta (puts) | -0.60 to -0.20 | Same |
| IV | > 20% for debit, > 30% for credit | Low IV = cheap gamma (buy), High IV = rich premium (sell) |
| Volume | > 500 | Liquidity for entry/exit |
| Vol/OI ratio | > 0.5 | Unusual new interest |
| Spread | < 10% of mid | Execution quality |
| Volume surge (daily/prev) | > 2× | Fresh positioning signal |

## Common Pitfalls

### QQQ Jun 12 (4 DTE) — ATM Calls/Puts
| Strike | Type | Volume | Prev Vol | Surge | Delta | IV | Premium (mid) |
|--------|------|--------|----------|-------|-------|-----|---------------|
| 719 | Call | 113,457 | 11,737 | **9.7×** | 0.525 | 27.8% | $8.86 |
| 720 | Call | 239,699 | 49,982 | **4.8×** | 0.506 | 27.9% | $8.39 |
| 721 | Call | 169,877 | 14,029 | **12.1×** | 0.487 | 27.7% | $7.69 |
| 719 | Put | 106,531 | 11,604 | **9.2×** | -0.475 | 27.4% | $7.94 |
| 720 | Put | 136,515 | 33,081 | **4.1×** | -0.494 | 26.8% | $8.05 |
| 721 | Put | 75,349 | 7,707 | **9.8×** | -0.513 | 27.4% | $8.44 |

### SPY Jun 12 (4 DTE) — ATM Calls/Puts
| Strike | Type | Volume | Prev Vol | Surge | Delta | IV | Premium (mid) |
|--------|------|--------|----------|-------|-------|-----|---------------|
| 742 | Call | 184,363 | 25,001 | **7.4×** | 0.527 | 17.5% | $5.83 |
| 743 | Call | 330,535 | 30,720 | **10.8×** | 0.498 | 17.3% | $5.27 ⭐ |
| 744 | Call | 407,779 | 41,493 | **9.8×** | 0.468 | 17.1% | $4.63 |
| 742 | Put | 374,523 | 38,524 | **9.7×** | -0.473 | 17.5% | $5.03 |
| 743 | Put | 272,670 | 29,071 | **9.4×** | -0.502 | 17.1% | $5.47 |
| 744 | Put | 155,558 | 33,955 | **4.6×** | -0.533 | 16.7% | $5.80 |

**Key 2026-06-08 Findings:**
- **Massive volume surge across all ATM strikes** (4-12× previous session) — indicates heavy positioning for Friday expiry
- **SPY IV extremely low (16-17%)** — favors long premium / debit strategies, NOT credit spreads
- **QQQ IV moderate (27-28%)** — directional plays viable, credit spreads still marginal
- **Market movers (penny stocks) lack options chains** — filter for liquid underlyings (QQQ, SPY, IWM, major tech)
- **0DTE (Jun 8) expired worthless** — confirmed theta trap; never hold 0DTE overnight
- **Volume/OI > 0.5 only on SPY 743C (2.58×)** — strongest directional signal of the scan

## Observed Volume Leaders (2026-06-05)

1. **Assuming all contracts have Greeks** — Only ~30-50% of chain contracts include Greeks on indicative feed. Filter explicitly.
2. **Ignoring pagination** — First page only has ~200 contracts, misses many strikes. Always loop on `next_page_token`.
3. **Using chain IV for Greeks** — Chain snapshot IV is indicative; verify with `option_snapshot` for precise Greeks.
4. **Stale prevDailyBar volume** — For volume surge calc, use `dailyBar.v / prevDailyBar.v` but verify `prevDailyBar` date is previous session.
5. **0DTE theta trap** — Theta accelerates exponentially in final 2 days. Never hold 0-1 DTE overnight unless scalping intraday.
6. **Penny stock movers lack options** — Market movers API returns microcaps with no options chains. Pre-filter for liquid underlyings (QQQ, SPY, IWM, AAPL, MSFT, NVDA, etc.) before pulling chains.
7. **IV regime dictates strategy** — SPY IV 16-17% = buy premium (long calls/puts, debit spreads). QQQ IV 27-28% = directional delta plays viable. Credit spreads need IV > 30%.
8. **Volume surge > OI ratio** — In fast-moving markets, `dailyBar.v / prevDailyBar.v` is more responsive than `dailyBar.v / openInterest` for detecting new interest.
9. **Delta slightly above 0.5 acceptable** — For liquid ATM strikes on QQQ/SPY, delta 0.47-0.53 is fine; gamma acceleration compensates.
10. **Snapshot endpoint for precise Greeks** — Use `mcp_alpaca_get_option_snapshot` for specific contracts (max ~50/symbol) after chain filtering to confirm delta/IV/theta before trading.

## Cron Integration

```yaml
# In cron.yaml
options-momentum-scanner:
  schedule: "*/15 * * * 1-5"  # Every 15 min market hours
  command: "python scripts/trading/options_momentum_scan.py"
  notify_on_complete: true
```

## Files Referenced
- `scripts/trading/options_momentum_scan.py` — Main scan script (to be created)
- `fractal-options-prediction` skill — For 30-45 DTE fractal/Fibonacci workflow