# Cloudflare Agent Setup Prompt

These are official instructions from Cloudflare to set up a good AI development environment for building and deploying on the Cloudflare platform.

## Install Cloudflare Skills and MCP servers

### Claude Code

```
claude plugin marketplace add cloudflare/skills
claude plugin install cloudflare@cloudflare
```

Then run `/reload-plugins` inside Claude to activate.

### Other Agents

Install skills:
```
npx -y skills add cloudflare/skills --skill '*' --yes --global
```

Register MCP servers (OAuth triggers on first use):

**Codex:**
```
codex mcp add cloudflare --url https://mcp.cloudflare.com/mcp
codex mcp add cloudflare-docs --url https://docs.mcp.cloudflare.com/mcp
codex mcp add cloudflare-bindings --url https://bindings.mcp.cloudflare.com/mcp
codex mcp add cloudflare-builds --url https://builds.mcp.cloudflare.com/mcp
codex mcp add cloudflare-observability --url https://observability.mcp.cloudflare.com/mcp
codex mcp login cloudflare
```

**OpenCode** (~/.config/opencode/opencode.jsonc):
```json
"cloudflare": { "type": "remote", "url": "https://mcp.cloudflare.com/mcp", "enabled": true, "oauth": {} },
"cloudflare-docs": { "type": "remote", "url": "https://docs.mcp.cloudflare.com/mcp", "enabled": true },
"cloudflare-bindings": { "type": "remote", "url": "https://bindings.mcp.cloudflare.com/mcp", "enabled": true, "oauth": {} },
"cloudflare-builds": { "type": "remote", "url": "https://builds.mcp.cloudflare.com/mcp", "enabled": true, "oauth": {} },
"cloudflare-observability": { "type": "remote", "url": "https://observability.mcp.cloudflare.com/mcp", "enabled": true, "oauth": {} }
```
Then: `opencode mcp auth cloudflare`

**Windsurf** (~/.codeium/windsurf/mcp_config.json):
```json
"cloudflare": { "serverUrl": "https://mcp.cloudflare.com/mcp" },
"cloudflare-docs": { "serverUrl": "https://docs.mcp.cloudflare.com/mcp" },
"cloudflare-bindings": { "serverUrl": "https://bindings.mcp.cloudflare.com/mcp" },
"cloudflare-builds": { "serverUrl": "https://builds.mcp.cloudflare.com/mcp" },
"cloudflare-observability": { "serverUrl": "https://observability.mcp.cloudflare.com/mcp" }
```

**Cursor/Copilot/Other** (mcp.json under mcpServers):
```json
"cloudflare": { "url": "https://mcp.cloudflare.com/mcp" },
"cloudflare-docs": { "url": "https://docs.mcp.cloudflare.com/mcp" },
"cloudflare-bindings": { "url": "https://bindings.mcp.cloudflare.com/mcp" },
"cloudflare-builds": { "url": "https://builds.mcp.cloudflare.com/mcp" },
"cloudflare-observability": { "url": "https://observability.mcp.cloudflare.com/mcp" }
```

Note: `cloudflare-docs` is public, no auth needed.

## MCP Server URLs

| Server | URL | Auth |
|--------|-----|------|
| cloudflare | https://mcp.cloudflare.com/mcp | OAuth |
| cloudflare-docs | https://docs.mcp.cloudflare.com/mcp | None (public) |
| cloudflare-bindings | https://bindings.mcp.cloudflare.com/mcp | OAuth |
| cloudflare-builds | https://builds.mcp.cloudflare.com/mcp | OAuth |
| cloudflare-observability | https://observability.mcp.cloudflare.com/mcp | OAuth |
