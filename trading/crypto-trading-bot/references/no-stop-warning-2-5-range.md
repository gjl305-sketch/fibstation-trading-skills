# No-Stop Warning: 2-5% Range Alert

## Pattern (2026-06-23)

Position at -3.84% underwater with NO stop orders active. Stop monitor only warns below -5%, but positions in the 2-5% range without stop protection represent a **risk exposure** that should trigger proactive alerts.

## Detection Logic

Add to stop monitor script after the -5% warning check:

```python
elif pl_pct < -2 and sell_orders_count == 0:
    alerts.append(f"🟡 NO STOP: {pl_str} — position unprotected, consider placing stop")
```

## Rationale

- Positions 2-5% underwater without stops are likely to breach -5% warning threshold
- The scanner found no hot signals (quiet market) — cleanup/reduction focus is appropriate
- AAVEUSD (-2.71%) and XRPUSD (-3.84%) both had no stop protection
- Voice alert threshold: Consider voice for positions >3% with no stop protection in quiet/scanner cycles

## Session 2026-06-23 Trigger Pattern

**Exact conditions that fired:**
- AAVEUSD: -2.71% P&L, 0 sell orders → warning trigger  
- XRPUSD: -3.34% P&L, 0 sell orders → warning trigger

**Voice template that was delivered:**
```text
Crypto scanner update. No hot tradable signals on Alpaca. Market in weak momentum state. AAVEUSD at negative two point seven one percent loss. XRPUSD at negative three point three four percent loss. No stop orders active on these positions. Position unprotected. Monitor closely.
```

Use this instead of HOT SIGNAL template when scanner is silent but positions lack protection.

## Check Command

```bash
# Check all crypto positions and their sell orders
python _check_crypto_pos.py
# Then check orders endpoint per symbol
curl -s -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/orders?status=open&symbols=XRPUSD"
```

## Voice Template Applied

For quiet market cycles with positions in warning zone (-2% to -5%) and NO stop protection:

```text
Crypto scanner update. No hot tradable signals on Alpaca. Market in weak momentum state.
AAVEUSD at negative three point three percent loss. No stop orders active. Position unprotected.
UNIUSD at negative one point eight percent loss. No stop orders active. Monitor closely.
```

**Escalation rule**: When `sell_orders_count == 0` on positions with `pl_pct < -0.02`, generate voice warning. This is NOT a healthy status.

## Related

See `references/crypto-stop-thresholds.md` for threshold definitions.