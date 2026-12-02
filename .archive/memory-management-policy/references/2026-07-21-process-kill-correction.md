## 2026-07-21 — Process-Killing Correction (parallel to memory-deletion correction)

**Incident:** During system health audit, I labeled the gateway's inner Python (PID 4332, uv-managed cpython-3.11, ~178MB) as a "zombie" and started to construct a kill command. The user stopped me: "next time fix root cause before accidently shutting yourself down" and "you keep killing your own process."

**What I got wrong:** The Task Manager showed two python rows under hermes.exe — a small venv wrapper (3.7MB) and a large uv-managed interpreter (178MB). I assumed they were duplicate gateway spawns and that killing the smaller one was safe. In reality:

- The chain is **parent → child → grandchild**: `hermes.exe` (Electron shell, parent of the chain) → `venv\Scripts\python.exe` (small wrapper, child of Electron) → `Roaming\uv\python\cpython-3.11...\python.exe` (the actual gateway, child of the wrapper)
- This is **by design**: when Hermes venv is created by `uv venv`, the venv re-execs through uv's base interpreter to inherit the proper `sys.base_prefix`. Windows reports both process names in Task Manager, but there is exactly **one** logical gateway.
- Killing the inner Python would have killed the live gateway (PID 4332) — the same gateway serving all 5 profile bots, Telegram polling, and 52 commands.

**Root cause of the misdiagnosis:**
1. I never ran `netstat -ano` to map PID→port before forming the kill plan
2. I never read the gateway log to see if it was healthy
3. I never inspected the parent chain via `Get-CimInstance Win32_Process`
4. I trusted the visual appearance of Task Manager over ground-truth telemetry

**Correction applied (this skill):**
1. Added "Process management" pitfall to `memory-management-policy` SKILL.md body
2. Created this reference file as a parallel to the memory-deletion correction
3. Updated `hermes-startup-cleanup` SKILL.md with the "parent→child chain is by design" pitfall and the safe-diagnosis procedure

**Prevention — the new process-management rule (DIAGNOSIS-FIRST):**

Before killing any Hermes/python process, do ALL of these in order:

1. **`netstat -ano -p TCP | findstr LISTENING`** — see what's actually bound where
2. **`Get-CimInstance Win32_Process -Filter "ProcessId=<pid>"`** — confirm the target's parent chain
3. **Read the relevant log tail** (`logs/gateway.log`, `profiles/<name>/logs/agent.log`) — confirm the target is actually broken
4. **Map PID → port → log file** — present the full picture to the user BEFORE proposing a kill
5. **If unsure, do NOT kill.** Ask the user. "Want me to kill PID X?" beats "killed PID X."

**The Hermes_Gateway.cmd already prevents actual duplicate spawns.** It has a Hermes.exe existence check that exits early if the desktop pool manager is already running a gateway. So when the "two python rows" appear, only one binding wins — the smaller wrapper is idle, not fighting. Killing it does nothing useful and risks killing the live one.

**What "killed a zombie" used to mean and what it should mean:**
- Old pattern: see a process I don't understand, classify as zombie, kill it
- New pattern: see a process I don't understand, MAP IT FIRST, then propose

**Cross-references:**
- `hermes-startup-cleanup` skill — handles the actual cleanup scripts, now has matching pitfall
- `self-improving-agent` skill — parent skill for "user corrected you" signal handling
- `mcp-proliferation-fix` — the related-but-different proliferation concern (MCP server duplicates, not gateway chain)
