# Server-Chat Outage Playbook (Fib Station :5000)

Diagnose a dead `/api/agent/chat` (default/research) or `/api/ag-ui` in this order.
Each step names the cheapest probe that settles it.

## 1. Classify the failure before touching anything

- One slow probe is not a wedge. Retry `/api/health` with a 20s+ timeout
  before declaring the server down; a single short-timeout failure under
  poller load is a transient blip, not a freeze.
- Read the error class, not just the status. A 503 from server chat means
  the model call failed — replicate the exact provider call from a shell
  to see the real code.
- `429 free-models-per-day` (free tier exhausted) and `402 Payment Required`
  (paid credits nearly gone) demand different fixes. Never rotate free
  model slugs to fix a 402.

## 2. Token-budget rule (the usual 402)

- OpenRouter reserves `max_tokens` against remaining credits up front. An
  uncapped server call defaults to a full-window reservation and 402s while
  the key still has thousands of tokens left for capped calls.
- Keep server-side calls on env knobs: `FIBO_CHAT_MODEL`,
  `FIBO_CHAT_MAX_TOKENS` (~900), `FIBO_CHAT_CONTEXT_CHARS` (~4000).
  ~5k tokens of remaining credit covers that shape with headroom.
- `.env` is re-read on every call (`_merged_env`), so model/cap changes
  take effect with no restart. `.py` edits require a child restart.

## 3. Quota reads (read-only, cheapest first)

- OpenRouter key: `GET /api/v1/auth/key` returns limit/usage; an HTTP 200
  with empty content on a tiny `max_tokens=5` probe means the lane works
  and the failure is budget, not auth.
- OmniRoute: `GET /api/keys` is the working quota/health readout. Other
  `/api/*` quota-shaped paths 404 — go straight to `/api/keys`.
- Test free slugs with a 5-token probe before routing traffic; a 429 on
  two distinct free slugs means the free pool is exhausted account-wide,
  not that the slug is wrong.

## 4. Restart discipline (child only, launcher never)

- Identify the port-5000 listener and its command line first. The `uv`
  `pythonw` child serves traffic; the `.venv` `pythonw` parent is the
  launcher and must never be killed.
- A parked supervisor does not respawn a killed child. After cycling the
  child, if `:5000` stays dark past ~30s, start via
  `scripts/start-fib-station.ps1` and verify `/api/health` reports the
  live project root — a 200 from a stale checkout is a false recovery.

## 5. Verify every chat tier independently after any fix

- Desk cards: `POST /api/agent/chat` per desk id; expect `owner=worker_edge`.
  A diagnostic-fallback reply proves transport while flagging worker-side
  decision-agent state as out of local scope.
- Server: same endpoint with `default` and `hermes-research`; expect
  `owner=server` with local-cache evidence in the reply.
- Surfaces: `POST /api/ag-ui` with `surfacesOnly:true`; expect
  `RUN_STARTED → STATE_SNAPSHOT → CUSTOM → RUN_FINISHED` with no hang.
- Ledger: `/api/ledger` returns `{state, source, ledgers}` — an
  `unavailable` state with healthy local trade-history means worker-side
  ledger emission is quiet, not that history is gone.
