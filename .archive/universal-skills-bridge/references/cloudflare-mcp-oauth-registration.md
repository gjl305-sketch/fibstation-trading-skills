# Cloudflare MCP Server Registration (OAuth Pattern)

Session 2026-07-26 — installed 11 Cloudflare skills + 5 Cloudflare MCP servers into Hermes default profile.

## TL;DR

| Server | URL | Auth | Status |
|--------|-----|------|--------|
| `cloudflare-docs` | `https://docs.mcp.cloudflare.com/mcp` | Public (none) | ✅ Enable directly |
| `cloudflare` | `https://mcp.cloudflare.com/mcp` | OAuth | ⏳ Needs browser auth |
| `cloudflare-bindings` | `https://bindings.mcp.cloudflare.com/mcp` | OAuth | ⏳ Needs browser auth |
| `cloudflare-builds` | `https://builds.mcp.cloudflare.com/mcp` | OAuth | ⏳ Needs browser auth |
| `cloudflare-observability` | `https://observability.mcp.cloudflare.com/mcp` | OAuth | ⏳ Needs browser auth |

## Prerequisites

Install Cloudflare skills first:

```bash
npx -y skills add cloudflare/skills --skill '*' --yes --global
```

This installs 11 skills to `~/.agents/skills/` and symlinks them for Hermes Agent. Detected as Hermes by the installer automatically.

## Registration Commands

### Public MCP (no auth) — cloudflare-docs

```bash
printf "n\ny\n" | hermes mcp add cloudflare-docs --url https://docs.mcp.cloudflare.com/mcp
```

- `"n"` = no upfront auth required
- `"y"` = enable all discovered tools

### OAuth MCP servers — the 4 others

These require OAuth which pops a browser. **Cannot be completed in a headless agent session.**

```bash
# This will save as disabled (auth: None) if you answer "n"
# This will hang (browser popup) if you answer "Y"
printf "Y\n" | hermes mcp add cloudflare --url https://mcp.cloudflare.com/mcp
```

After successful browser auth, the server appears enabled. To re-auth:

```bash
hermes mcp reauth --all
```

## Pitfalls

- **`hermes mcp login <name>` only works if** the server was configured with `auth=oauth` from the start. If you answered "n" at the auth question, the server gets `auth: None` and `hermes mcp login` says "server not configured for OAuth". The fix: remove and re-add with "Y".
- **OAuth hangs in headless/CLI sessions** — the flow tries to open a browser. The user must run `hermes mcp reauth --all` from their own terminal.
- **CLOUDFLARE_API_TOKEN** may already be set in the environment, but it does NOT replace the OAuth flow for these MCP servers — the OAuth is separate from the REST API token.
- **`hermes mcp add` timeout** — the connection test can take up to 30s before prompting. If the server returns 401, it immediately fails and asks "Save config anyway (you can test later)?" — answer "y" to save as disabled for later OAuth.
- **Disabled servers** are saved with `enabled: false` in config.yaml. They don't load tools until enabled. Enable via `hermes mcp configure <name>` or by editing config.

## Critical: Stdio MCP "Enable all tools?" Prompt vs HTTP MCP

The above `printf`-piping approach works for **HTTP MCP servers** (cloudflare-docs et al.) because the prompt uses stdin directly. For **stdio MCP servers** (command + args, e.g. `ruflo` via `npx`), the "Enable all N tools?" prompt reads from the TTY, NOT stdin. Piping `echo "y"` or `printf` does NOT work — it always shows "Cancelled — server not saved."

**Cloudflare's 5 servers are HTTP-based** so the `printf` approach works fine for them. This note is for stdio servers you add alongside them. Fix: run `hermes mcp add` from a desktop terminal and type "y" manually.