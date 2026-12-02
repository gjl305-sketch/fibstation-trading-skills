# Fib Station "crashing?" triage + false alarms

When the user reports the server "crashing" with a browser console dump:

1. curl `http://127.0.0.1:5000/api/health` and `GET /`. A 200 on both means
   the server is alive — the console dump is the report, not a crash. Diagnose
   each console line individually before touching anything.
2. **503 on `/api/market/clock` / `/api/ledger`** with body
   `{"state":"unavailable","source":"desk_worker"}` or code
   `worker_ledger_ingress_required` is BY DESIGN degraded-mode, not a failure:
   `/api/health` `worker_ingress.connected_workers < expected_workers` means
   the CF desk workers aren't pushing snapshots (market closed / weekend).
   Fib Station never renders stale broker data — don't "fix" the server for it.
   If connected_workers stays 0 during trading hours, chase the CF workers,
   not this server.
3. **TradingView widget 403 spam** (`www.tradingview-widget.com/support/
support-portal-problems/`) is external widget noise — ignore.
4. **`Unrecognized feature: 'web-share'`** — Chrome deprecation warning,
   harmless.
5. **`{{ yc.embedUrl }}` 404 / "never resolved — rendered as empty"** —
   dc-runtime template artifacts, low priority.
