# Fib Station Dashboard — Add-an-Agent-Tab Pattern (e.g. BROKER tab)

Reusable recipe for adding a new per-agent desk tab to the Fib Station `index.html`
(vanilla SC-template, `support.js` compiler). Proven when adding the BROKER tab
(next to LEDGER) that shows each agent's real broker account data.

## Key facts (verified 2026-07-16)
- Live file = root `index.html` (served by `scripts/windows_fib_station_server.py`,
  `INDEX_FILE = PROJECT_ROOT / "index.html"`). `dist/index.html` is stale — ignore it.
- App logic is in ONE `<script type="text/x-dc" data-dc-script>` block.
- The SC compiler (`support.js`) does NOT catch JS syntax errors. Always
  `node --check` the extracted script block before declaring done.
- `resolve()` supports `===`, `!==`, `==`, `!`, and dotted paths. It does NOT
  support inline ternaries in `{{ }}`. Precompute styled/formatted fields in JS.

## Edit sequence (all in root index.html)
1. **Data**: in `loadAgents()` the broker data is already fetched (e.g. Alpaca
   `posList` from `/api/hermes/positions`, Tradier positions, Moomoo account).
   The bug pattern: data was fetched but never stored on the agent. Add a helper
   `positionsFor(agentId)` that maps the raw API shapes into a uniform list:
   `{ sym, qty, side:'LONG'|'SHORT', avg, mkt, pnl }`, with precomputed
   `sideStyle`, `pnlStyle`, `qtyStr`, `avgStr`, `mktStr`, `pnlStr` (so the template
   needs no inline ternaries). Moomoo net positions can be derived from the
   decision ledger (`t.broker === 'moomoo'` -> net qty by symbol).
2. **Store on agent**: in the `setState` patch loop, add
   `positions: positionsFor(a.id)` plus scalar fields like `buyingPower`, `cash`
   (Alpaca-only -- other APIs don't return BP in `loadAgents`).
3. **Tab button**: add the key to `tabDefs` near line ~3292:
   `['chart','CHART'], ['chat','CHAT'], ['broker','BROKER'], ['params','PARAMS'], ['ledger','LEDGER']`.
4. **Render flag**: in the per-agent computed object, add
   `showBroker: a.tab === 'broker'` next to `showChart/showChat/...`.
5. **Computed block**: add a `broker` object (computed, not stored) summing
   positions: `longs`, `shorts`, `grossStr`, `upnl`, `upnlStr`, `upnlStyle`,
   `bpStr`, `cashStr`, `equityStr`, and `posList` (the array to iterate).
6. **Template panel**: after the LEDGER `</sc-if>` (search `<!-- card footer -->`),
   insert a new `<sc-if value="{{ a.showBroker }}">` panel with a sticky 4-column
   KPI header (EQUITY / BUY PWR / UNREAL PnL / POS L/S) and a scrollable
   `<sc-for list="{{ a.broker.posList }}" as="p">` body. Use `sc-if` for the
   empty state: `value="{{ a.broker.posList.length === 0 }}"`.
7. **Poll cadence**: `loadAgents()` is polled in `componentDidMount` (the `poll()`
   helper). For live broker feel, 20s is reasonable (default was 45s). Watch
   free-tier API rate limits if you lower further.

## Verification (do all three)
```bash
# 1. extract x-dc script and syntax-check
python - <<'PY'
import re
f=open('index.html',encoding='utf-8',errors='ignore').read()
m=re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', f)
open(r'C:/Users/germi/AppData/Local/Temp/app.js','w').write(m.group(1))
PY
node --check "C:/Users/germi/AppData/Local/Temp/app.js" && echo SYNTAX_OK

# 2. confirm live served file changed (no restart needed -- server reads disk)
curl -s http://127.0.0.1:5000/ | grep -c "a.broker.equityStr"

# 3. infra up
netstat -ano | grep -E ":(5000|11111)" | grep LISTENING
```
Then hard-refresh `http://127.0.0.1:5000/` in the browser.

## AG-UI note
Do NOT try to wire live updates via `/api/ag-ui` -- it's a POST chat-run (one
inference streamed as SSE), not a state-push channel, and there is no
`EventSource` in the frontend. Use the existing REST + poll cycle. True push
would require a new server-side `/api/hermes/stream` SSE endpoint first.
