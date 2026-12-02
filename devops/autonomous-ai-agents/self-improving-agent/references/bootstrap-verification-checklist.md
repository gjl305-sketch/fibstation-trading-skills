# Complete System Bootstrap Verification Checklist

**Context**: Single comprehensive pattern for verifying the entire Hermes + trading infrastructure stack on session boot. Combines all individual verification steps into one repeatable procedure.

**Trigger**: User invokes `self-improving-agent` skill or says "load everything + self improvement loop" or "full system audit".

---

## Procedure

### 1. Load Bootstrap Documents
```bash
read_file(C:/Users/germi/AppData/Local/hermes/prefill_boot.md)
read_file(C:/Users/germi/AppData/Local/hermes/context-notes.md)
```
Verify both exist and are current (date, model, disk %, gateway status).

### 2. Load Core Skills
```python
skill_view("autonomous-ai-agents/self-improving-agent")
skill_view("autonomous-ai-agents/honcho")
skill_view("autonomous-ai-agents/hermes-agent")
skill_view("autonomous-ai-agents/shared-notes")  # if exists
```

### 3. Honcho Memory Verification
```python
honcho_profile(peer="user")      # Must return 15+ facts
honcho_context()                 # Current session context
```
**Red flag**: Empty peer card → check deriver logs for "Missing API key" or "ValidationException".

### 4. Docker / Local Services Health
```bash
docker ps -a                       # All 4 Honcho containers Up (api, deriver, pgvector, redis)
curl http://localhost:8000/health  # {"status":"ok"}
docker logs germi-deriver --tail 30 | grep -E "dream|Dream|processed|batch"
```
**Container naming**: Uses project prefix (`germi-*`), NOT `honcho-*`.

### 5. Pieces OS Verification
```bash
curl -s http://localhost:39300/model_context_protocol/2025-03-26/mcp --connect-timeout 3
# 400 = alive (needs mcp-session-id header), 000 = dead
```

### 6. Gateway Verification
```bash
hermes gateway status              # Check PID, task scheduler status
netstat -ano | findstr "149.154"  # Telegram ESTABLISHED connection
# If no Telegram socket: gateway may need /restart
```

### 7. Dashboard Server Verification
```bash
netstat -ano | findstr "8770"     # PID listening on 127.0.0.1:8770
python3 -c "
import urllib.request
r = urllib.request.urlopen('http://127.0.0.1:8770/api/health', timeout=5)
print(r.read())
"
# Note: curl rejects HTTP/0.9 ("Received HTTP/0.9 when not allowed") — browser/SSE work
```

### 8. Ruflo MCP Verification
```python
mcp_ruflo_embeddings_status()     # ONNX 384-dim initialized
mcp_ruflo_system_health()         # 80+/100 healthy
mcp_ruflo_memory_search(query="recent session context")
mcp_ruflo_agentdb_pattern_search(query="trading boot patterns")
```

### 9. Cron Job Health (Multi-Profile)
```bash
cronjob(action="list")                    # Current profile
cat $HERMES_HOME/profiles/*/cron/jobs.json | python3 -c "
import json,sys; d=json.load(sys.stdin); 
[print(f'{j[\"name\"]}: enabled={j[\"enabled\"]}, status={j.get(\"last_status\",\"?\")}') for j in d['jobs']]"
```
**Expected (June 2026)**:
- `cloudforge`: 31 jobs, 31 enabled, all `ok` → **ACTIVE SCHEDULER**
- `default`: 33 jobs, 9 enabled (origin-delivery jobs)
- `hermes-trading`: 31 jobs, 0 enabled (intentional duplicates)

**Delivery target**: `deliver: "origin"` works; `telegram:chat_id:thread_id` fails with "platform not configured".

### 10. Alpaca Account & Positions
```python
mcp_alpaca_get_account_info()     # Equity, BP, PDT status, options level
mcp_alpaca_get_all_positions()    # Current positions with P&L
```

### 11. Disk Space
```bash
df -h                              # Monitor % used, free space
```

### 12. Output System Recap
Format:
```
✅ Bootstrap loaded
Model: [model]
Cron: [profile] [X/Y enabled, Z errors]
Honcho: [status, facts]
Gateway: [PID, Telegram connected?]
Pieces: [alive/dead]
Dashboard: [port, PID]
Disk: [X% used]
```
Then: **"What would you like to work on?"**

---

## Key Learnings from June 17, 2026 Session

- All verification steps passed except Telegram socket visibility
- Dashboard HTTP/0.9 quirk is cosmetic (curl/Python client only)
- `cloudforge` confirmed as single active scheduler — do NOT enable duplicates
- `context-notes.md` and `prefill_boot.md` were already synchronized
- Ruflo MCP embeddings (all-MiniLM-L6-v2) already initialized
- Honcho deriver processing batches (409 processed, 0 pending)

---

## Related Patterns
- Pattern 3: Cron Job Health Verification Checklist
- Pattern 15: Post-Restart Verification Protocol
- Pattern 19: Dashboard Server Launch Pattern (Windows/MSYS)
- Pattern 22: Multi-Profile Cron Architecture Confirmation