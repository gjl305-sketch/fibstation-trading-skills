# MCP server process identification + mcp-stderr.log (2026-08-05)

Session where the user said "check the 30 processes running from hermes dashboard",
then clarified "bro i was looking at task manager it was ruflo deamon and scripts
from hermes check the logs". Two learnings:

## 1. There is no "/processes" endpoint — the process list is not a route

The dashboard serves `/api/health`, `/api/hermes/agents`, `/api/hermes/stats`,
etc. There is no `/api/hermes/processes` or equivalent. The bridge filesystem
search (grep for "processes" across hermes-bridge.py / bridge/*.py / index.html)
only surfaces the "Fib Station process unreachable" health-chip string and
unrelated "processed" counter variables. So when the user references "processes
from the dashboard", they almost always mean **the Windows Task Manager list of
all Hermes/trading processes** — not an in-app endpoint. Go to the process tree.

## 2. The process signatures observed (healthy system)

| PID class | Signature | Identity |
|---|---|---|
| 2× `python.exe` | `-m hermes_cli.main serve` — one venv, one `Roaming\uv\python\...` | Gateway serve chain (venv → uv child), BY DESIGN |
| 1× `uvx.exe` | `uvx --with mcp<2.0.0 mcp-server-time` | mcp-time stdio MCP |
| 2× `python.exe` | `...\AppData\Local\uv\cache\archive-v0\...\Scripts\python.exe` | Ruflo (claude-flow-mcp) children |
| 5× `Hermes.exe` | Electron main/GPU/network/renderer/audio | Desktop app (normal) |

## 3. Command-line retrieval (not tasklist)

`tasklist` shows Name + memory only. To map PIDs to servers, pull command lines
via a `.ps1` file (inline PowerShell in `terminal()` mangles `$_` through bash):

```powershell
Get-CimInstance Win32_Process -Filter "Name like '%python%' or Name like '%node%' or Name like '%uvx%' or Name like '%npx%' or Name like '%cmd.exe%'" | Select-Object ProcessId,Name,CommandLine | Format-Table -AutoSize -Wrap
```

## 4. The mcp-stderr.log check (the real "check the logs" answer)

File: `C:\Users\germi\AppData\Local\hermes\logs\mcp-stderr.log`

Format per spawn:
```
===== [2026-08-04 21:11:51] starting MCP server 'mcp-time' =====
===== [2026-08-04 21:11:51] starting MCP server 'ruflo' =====
[2026-08-05T02:11:57.895Z] INFO [claude-flow-mcp] (mcp-...) Starting in stdio mode
```

- A clean server = its `starting <name>` line is followed by nothing (or a
  claude-flow INFO line).
- A **failed** server = an error line immediately after its header. Real example
  (this session): copilotkit was configured as `python -m copilotkit_mcp`, a
  module that does not exist → log showed `python.EXE: No module named
  copilotkit_mcp` on every spawn. That IS how a phantom MCP entry surfaces, and
  it cross-confirms the process-tree finding.

## 5. Conclusion reached

All processes were legit (gateway serve chain + mcp-time + ruflo children). The
only error in the logs was the already-fixed copilotkit phantom module. Triage =
process signatures (cmdline) + mcp-stderr.log, never a blanket kill.
