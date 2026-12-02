# Alpaca MCP Tool Fallback — 2026-06-09

## Situation
The requested Alpaca MCP tools (`get_all_positions`, `get_account_info`) were not exposed in the active Hermes session. Inspection showed no running Alpaca MCP process and the global MCP config only referenced Claude Flow, not Alpaca.

## Fallback pattern
Use the same Alpaca REST endpoints behind those MCP tools:

- Positions: `GET https://paper-api.alpaca.markets/v2/positions`
- Account: `GET https://paper-api.alpaca.markets/v2/account`
- Live account variant: `GET https://api.alpaca.markets/v2/account`

Credential order:
1. `ALPACA_API_KEY` / `ALPACA_SECRET_KEY` from environment
2. `ALPACA_API_KEY` / `ALPACA_SECRET_KEY` from `C:\Users\germi\AppData\Local\hermes\config.yaml`
3. Do not trust stale hardcoded keys in old debug scripts; verify with `/v2/account`.

## P&L calculation
Use account-level day P&L as:

```text
today_pnl = float(account.equity) - float(account.last_equity)
today_pnl_pct = today_pnl / float(account.last_equity)
```

Position intraday P&L (`sum(position.unrealized_intraday_pl)`) can differ materially from account-level day P&L because realized trades, cash changes, fees, crypto/stock mix, and account adjustments are included at the account level.

## 2026-06-09 result
- Account: paper Alpaca account `PA3KYCQ9AO80`
- Equity: `$106,821.87`
- Last equity: `$107,732.35`
- Account day P&L: `-$910.48 (-0.85%)`
- Position intraday P&L sum: `-$160.66`
- 15 open positions, mixed crypto and US equity.

## Operational rule
If MCP Alpaca tools are unavailable, do not stall. Fall back to REST, summarize positions/account cleanly, and keep credentials internal.
