# npm/pip Skill Installation Patterns (2026-06-14)

## CopilotKit Skills

**Command**: `npx copilotkit@latest skills install`
**Installs to**: `~/.agents/skills/` (NOT Hermes skills dir)
**Skills**: 11 total — a2ui-renderer, copilotkit-agui, copilotkit-contribute, copilotkit-debug, copilotkit-develop, copilotkit-integrations, copilotkit-self-update, copilotkit-setup (High Risk), copilotkit-upgrade, react-core, runtime
**Security**: Gen "Safe" on all, Socket 0 alerts. Snyk: 1 High Risk (setup), 4 Med Risk (agui, integrations, self-update, runtime), 6 Low Risk
**Note**: These are NOT Hermes skills — won't appear in `hermes skills list`. They're CopilotKit ecosystem skills for agents that support the `~/.agents/skills/` directory.

## Agent Reach

**Install**: `pip install https://github.com/Panniantong/agent-reach/archive/main.zip` (into Hermes venv)
**Binary**: `.venv/Scripts/agent-reach` (Windows) — may not be in MSYS bash PATH, use full path
**Skills**: Auto-installed to `~/.agents/skills/agent-reach` and `~/.claude/skills/agent-reach`
**Channels**: 5/13 active out of box (GitHub, V2EX, RSS, Jina Reader, Bilibili search)
**Optional**: Twitter/X, Reddit, XiaoHongShu, Xiaoyuzhou podcast, Xueqiu, LinkedIn

### Agent Reach Pitfalls
1. Binary not in MSYS PATH → use `/c/Users/germi/.venv/Scripts/agent-reach`
2. `--no-deps` install skips loguru → must reinstall with deps
3. Deps bump hermes-agent pins → re-pin after install (see venv dependency conflict pitfall)

## addyosmani/agent-skills

**Clone**: `git clone https://github.com/addyosmani/agent-skills.git`
**Location**: User's home dir (e.g. `C:\Users\germi\agent-skills`)
**Contents**: 90 files — SKILL.md per skill, hooks, CLAUDE.md, AGENTS.md
**Security audit**: Clean. Shell hooks are standard HTTP cache (sdd-cache) and session injection. No suspicious patterns.
**Skills**: /spec, /plan, /build, /test, /review, /code-simplify, /ship — full dev lifecycle

## Venv Dependency Conflict Resolution

When installing pip packages into the same venv as hermes-agent:

1. Check current hermes-agent pins: `pip show hermes-agent | grep Requires`
2. After install, re-pin: `pip install packaging==26.0 pyyaml==6.0.3 requests==2.33.0 rich==14.3.3 tzdata==2025.3 'urllib3>=2.7.0,<3'`
3. Watch for alpaca-trade-api: requires `urllib3<2` — conflicts with hermes-agent's `urllib3>=2.7.0`
4. Verify: `pip check` (shows remaining conflicts)
