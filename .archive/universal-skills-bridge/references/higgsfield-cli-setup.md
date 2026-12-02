# Higgsfield CLI Setup on Windows (Hermes Agent)

## Overview
Higgsfield provides 30+ models for image/video generation via CLI and MCP. The standard `npm i -g @higgsfield/cli` install fails on Windows due to GitHub Releases download issues. This reference documents the working workaround and the full setup flow.

## The Problem
```bash
npm i -g @higgsfield/cli
# npm error: tar (child): Cannot connect to higgsfield/cli/vendor/hf_1.1.19_windows_amd64.tar.gz: resolve failed
```
The postinstall script downloads a prebuilt binary from GitHub Releases. On Windows (MSYS/Git Bash), the `tar` invocation fails to resolve the URL.

## Working Workaround (Verified 2026-07-26)

### 1. Download the binary directly
```bash
# From GitHub Releases - get the latest windows_amd64.tar.gz
curl -fsSL -o hf_windows.tar.gz \
  https://github.com/higgsfield-ai/cli/releases/download/v1.1.19/hf_1.1.19_windows_amd64.tar.gz
```
Check the [releases page](https://github.com/higgsfield-ai/cli/releases) for the latest version.

### 2. Extract to npm global folder
```bash
tar -xzf hf_windows.tar.gz -C /c/Users/germi/AppData/Roaming/npm/
```
This places `hf.exe` in the npm global bin folder (already on PATH for both PowerShell and MSYS).

### 3. Verify
```bash
/c/Users/germi/AppData/Roaming/npm/hf.exe --version
# higgsfield 1.1.19 (b4d50611626457d9e328ddd26014ebba0af31c3c) built 2026-07-18T16:50:51Z
```

### 4. Authenticate (requires LOCAL browser on Windows)
```bash
hf auth login
```
Opens `https://clerk.higgsfield.ai/oauth/authorize?...` in the **local Windows browser**. Sign in to Higgsfield account, approve, then return to terminal. Cannot be completed in a remote/headless session — OAuth callback runs on `http://localhost:8765/callback`.

### 5. Install companion skills
```bash
npx skills add higgsfield-ai/skills
```
This installs skills to `~/.agents/skills/` (universal agents ecosystem). Then bridge to Hermes:
```bash
mkdir -p /c/Users/germi/AppData/Local/hermes/skills/creative/higgsfield/
cp /c/Users/germi/.agents/skills/higgsfield/SKILL.md /c/Users/germi/AppData/Local/hermes/skills/creative/higgsfield/SKILL.md
```
Verify: `skill_view(name="higgsfield")`
Category: `creative` (image/video generation).

## MCP Server Alternative
Instead of CLI, add the MCP server directly to Hermes config:
```yaml
# In profile config.yaml
mcp_servers:
  higgsfield:
    transport: streamable-http
    url: https://mcp.higgsfield.ai/mcp
    enabled: true
```
Then `hermes mcp add higgsfield` (or restart gateway). No auth needed for MCP — it uses the same Higgsfield account via browser OAuth on first tool call.

## Files Created
- `hf.exe` in `%APPDATA%\npm\` (on PATH if npm global bin is in PATH)
- Auth token stored in Higgsfield CLI config (~/.config/higgsfield/ or %APPDATA%\higgsfield\)
- Skills in `~/.agents/skills/higgsfield/` and bridged to Hermes `skills/creative/higgsfield/`

## Pitfalls
| Issue | Fix |
|-------|-----|
| `npm i -g @higgsfield/cli` fails | Use direct download + extract workaround |
| `hf auth login` hangs / no browser | Run in local Windows terminal, not remote/SSH |
| `npx skills add` not found | `npm i -g @ant-design/skills` or use the CLI's built-in skill installer if available |
| Skills not visible in Hermes | Bridge from `~/.agents/skills/` to `~/AppData/Local/hermes/skills/<category>/` |

## Related
- `universal-skills-bridge` skill: covers the `npx skills add` → Hermes bridge workflow
- `hermes-agent` skill: covers `hermes skills install` and `hermes mcp add` commands
- MCP server URL: `https://mcp.higgsfield.ai/mcp` (Streamable HTTP transport)