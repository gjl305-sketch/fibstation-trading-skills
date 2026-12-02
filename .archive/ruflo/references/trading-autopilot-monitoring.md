# Trading Account Autopilot Monitoring

Combine Ruflo autopilot goals + no_agent cron jobs + a dashboard /api/ruflo endpoint
for persistent, cross-session trading account monitoring.

## Architecture

```
Cron job (no_agent) ──→ snapshot JSON ──→ .claude-flow/data/
                                              ↓
Autopilot goals  ─────→ memory_store(namespace="autopilot")
                                              ↓
Dashboard API    ─────→ /api/ruflo reads snapshot dir + daemon state
                                              ↓
Ruflo daemon     ─────→ background workers process / learn from snapshots
```

## Setup

### 1. Create the monitoring script

Place in Hermes scripts dir. It should:
- Call Alpaca/Moomoo APIs for account equity, P&L, positions
- Detect anomalies (stop violations, drawdown, profit targets)
- Write timestamped JSON snapshots to `~/.claude-flow/data/`

### 2. Schedule as a no_agent cron job

```bash
schedule: "*/15 9-16 * * 1-5"   # Mon-Fri market hours
no_agent: true
script: "trading-perf-monitor.py"
deliver: "local"   # output saved, no live delivery
```

### 3. Store autopilot goals

Via `mcp_ruflo_memory_store` (namespace="autopilot"):

```
key: "autopilot:goal:trading-monitor"
value: "Monitor all trading accounts every 15 min..."
```

Then configure autopilot: `mcp_ruflo_autopilot_config(maxIterations=500, timeoutMinutes=1440)`

### 4. Add dashboard endpoint

In the Python dashboard server:

```python
def fetch_ruflo_status():
    state_file = Path.home() / ".claude-flow" / "daemon-state.json"
    if state_file.exists():
        state = json.loads(state_file.read_bytes())
        result["daemon"] = "running" if state.get("running") else "stopped"
        result["workers"] = state.get("workers", [])
    snapshots = sorted(RUFLO_DATA.glob("account-snapshot-*.json"))
    for s in snapshots[-5:]:
        result["snapshots"].append(json.loads(s.read_bytes()))
    return result
```

Register as GET route: `self.path == "/api/ruflo"` → `self._json(fetch_ruflo_status())`

### 5. Dashboard HTML

Add a Monitor tab with glassmorphic stats cards showing daemon status, snapshot count, and worker count.

## Hermes Self-Scan (companion cron)

Same architecture but scans the Hermes agent itself:
- Syntax check all scripts
- Find orphaned scripts (not in config.yaml or cron)
- Check disk usage
- Verify dashboard/chat servers are running

Schedule: `0 */6 * * *` as no_agent.

## Verification

```bash
cat ~/.claude-flow/daemon.pid
cat ~/.claude-flow/daemon-state.json | head -5
ls ~/.claude-flow/data/
curl http://localhost:PORT/api/ruflo
```