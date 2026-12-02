# Alpaca Options Chain Cron Scan — 2026-06-08 23:24 ET (Sunday Post-Market, v3)

## Summary
Ran the 15-min scheduled options scanner via Hermes cron. Scanned QQQ and SPY option chains (0-14 DTE) using Alpaca indicative feed. Found 3 actionable QQQ setups; SPY IV too low for premium selling.

## Key Findings

### IV Regime Divergence
| Underlying | IV Range (weeklies) | Regime | Implication |
|------------|---------------------|--------|-------------|
| **QQQ** | 31–39% | **ELEVATED** | Directional delta plays viable; credit spreads on high-IV strikes |
| **SPY** | 16–26% | **LOW** | Avoid premium selling; long premium if directional |

### Greeks Availability (Indicative Feed) — **CONFIRMED**
| Expiry Type | Greeks in Chain Snapshot? | Greeks via Snapshot Tool? |
|-------------|---------------------------|---------------------------|
| 0DTE (today) | ❌ No (only quote/bar data) | ✅ Yes (use `mcp_alpaca_get_option_snapshot`) |
| 1DTE (Mon) | ✅ Yes | ✅ Yes |
| 2+ DTE (Tue+) | ✅ Yes | ✅ Yes |

**Correction from prior docs**: 1+ DTE weeklies DO include full Greeks + IV in the chain snapshot. Only 0DTE lacks Greeks in the chain.

### Top 3 Setups (All QQQ)

| # | Contract | DTE | Delta | IV | Vol Ratio | Bid/Ask | Strategy |
|---|----------|-----|-------|-----|-----------|---------|----------|
| 1 | QQQ 2026-06-11 CALL $720 | 3 | 0.41 | 34% | **2.61×** | $5.18/$5.25 | Bullish delta play |
| 2 | QQQ 2026-06-10 PUT $715 | 2 | -0.48 | 38% | **1.75×** | $5.43/$5.48 | High IV — credit spread or hedge |
| 3 | QQQ 2026-06-11 PUT $715 | 3 | -0.48 | 32% | **1.99×** | $6.51/$6.57 | Bearish delta play |

### Flow Observations
- **QQQ**: Heavy call AND put volume at 715–720 strikes → straddle positioning around $715–720
- **SPY**: Call volume concentrated at 740–750 (OTM), put volume at 735 → bullish skew but low IV
- **Volume surge** (current vs prior day) is the strongest signal — all top setups >1.5×

### Technical Notes
- Chain snapshot returns double-encoded JSON: `{"result": "{\"next_page_token\":...,\"snapshots\":{...}}"}`
- Pagination: use `next_page_token` in subsequent `page_token` param
- `mcp_alpaca_get_option_snapshot` with `feed=indicative` returns Greeks for specific contracts (OPRA fails 403 without agreement)
- Strike range filter (`strike_price_gte/lte`) works but returns limited strikes per page; paginate for full chain

## Action Items
- [ ] Build automated volume-surge filter directly in chain parsing (avoid snapshot round-trip for 1+ DTE)
- [ ] Add SPY IV regime check — skip premium-selling when IV < 25%
- [ ] Track QQQ 715/720 straddle volume as sentiment indicator