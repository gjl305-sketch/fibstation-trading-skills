# Gateway State JSON Debugging

## Problem
Agent cards in Fib Station UI flicker between "Active" and "Idle". The `gateway_state.json` file controls whether agents show as running.

## Root Cause
The Fib Station reads `gateway_state.json` from multiple locations:
1. `~/.hermes/gateway_state.json` (root)
2. `~/.hermes/profiles/<profile>/gateway_state.json` (per-profile)

The bridge picks the **newest `updated_at`** across all files. If the root file shows `"stopped"` (dead PID) but profile files are older and show `"running"`, the bridge reads the root → agents show "Idle".

## State File Format
```json
{
  "pid": 13860,
  "kind": "hermes-gateway",
  "gateway_state": "running",
  "platforms": {
    "telegram": {
      "state": "connected",
      "updated_at": "2026-07-16T12:00:00.000000Z"
    }
  },
  "updated_at": "2026-07-16T12:00:00.000000Z",
  "served_profiles": ["default", "hermes-trading", "moomoo", "tradier"]
}
```

## Quick Fix
If agents show "Idle" but the gateway is running:
1. Find the gateway PID: `tasklist | grep python | grep gateway`
2. Update the state file with the current PID and `"gateway_state": "running"`
3. Verify: `curl -s http://localhost:5000/api/hermes/agents | python -c "import json,sys; d=json.load(sys.stdin); print(d.get('gateway',{}).get('gateway','?'))"`

## Task Scheduler Persistence
Three tasks must be ENABLED for daemon persistence:
- `Hermes_Gateway` — default profile gateway
- `HermesWSStream` — WebSocket streaming
- `Hermes_Gateway_hermes-trading` — trading profile gateway

Check: `schtasks /query /tn Hermes_Gateway /fo LIST` (Status should be "Ready")
Enable: `schtasks /change /tn Hermes_Gateway /enable`

## Agent Status Logic (Frontend)
- `hermes-trading`: `alpacaOk && gatewayRunning ? 'Active' : 'Idle'`
- `moomoo`: `moomooOk ? 'Active' : 'Idle'`
- `tradier`: `tradierOk ? 'Active' : 'Idle'`
- `hermes-Overseer`: `gatewayRunning ? 'Active' : 'Idle'`

Where `gatewayRunning = agentsRes.gateway.gateway === 'running'`

## Frontend Hysteresis Fix (2026-07-16)

Even after fixing gateway_state.json, agents still flicker because health checks are polled every 30-60s and transient failures (Moomoo OpenD reconnecting, Alpaca stream timeout, system load) cause the "ok" condition to momentarily flip false.

**Fix**: Add a `_stableStatus(agentId, okCondition, currentStatus)` method to the frontend component that requires 3 consecutive failures before flipping to Idle:

```javascript
// Add as instance method on the main component class (before componentDidMount):
_stableStatus(agentId, okCondition, currentStatus) {
  if (!this._statusFailCount) this._statusFailCount = {};
  if (okCondition) {
    this._statusFailCount[agentId] = 0;
    return currentStatus === 'Paused' ? 'Paused' : 'Active';
  }
  this._statusFailCount[agentId] = (this._statusFailCount[agentId] || 0) + 1;
  if (this._statusFailCount[agentId] < 3) {
    return currentStatus === 'Paused' ? 'Paused' : (currentStatus === 'Idle' ? 'Active' : currentStatus);
  }
  return 'Idle';
}
```

Then replace all direct status assignments:
- `alpacaOk && gatewayRunning ? ... : 'Idle'` → `this._stableStatus('hermes-trading', alpacaOk && gatewayRunning, a.status)`
- `moomooOk ? 'Active' : 'Idle'` → `this._stableStatus('moomoo', moomooOk, a.status)`
- `tradierOk ? ... : 'Idle'` → `this._stableStatus('tradier', tradierOk, a.status)`
- `gatewayRunning ? ... : 'Idle'` → `this._stableStatus('hermes-oversight', gatewayRunning, a.status)`
- Stream-based: `stream.streamOk ? 'Active' : 'Idle'` → `this._stableStatus(agent.id + ':stream', stream.streamOk, agent.status)`

**Why 3 failures**: Single failures are almost always transient (Moomoo reconnect, brief timeout). 3 consecutive failures (~90-180s at 30-60s poll intervals) indicates a real outage.
