# Cloudflare Workers Agent Patterns

## Multi-Repo Agent Architecture

When managing multiple repos (e.g., JProfit-Quantum-Nexus on Cloudflare Workers + hermes-trading on Windows):

- Each repo has its OWN: Telegram bot token, Alpaca API keys, cron jobs, Durable Objects
- Shared patterns: both use `sendTelegramNotificationOnce` for cron-driven notifications
- Deployment: Cloudflare Workers via `npx wrangler deploy`, Windows via Task Scheduler

## Telegram Notification Deduplication

Always use `sendTelegramNotificationOnce(env, dedupeKey, fingerprint, text, ttlSeconds)` for:
- Cron job outputs (scans, monitors)
- Automated trade execution notifications
- Portfolio management actions

Never use `sendTelegramNotification(env, text)` from:
- 1-min position monitors
- Any loop that fires more than once per 5 minutes
- Concentration trim / rebalancing logic

## Git Push Issues with Large Repos

If `git push` times out on large commits (100+ files):
1. `git config http.postBuffer 524288000`
2. Push in smaller chunks: `git add -p` → multiple commits
3. Use `gh pr create` + merge via web UI as fallback
4. Avoid committing generated files (node_modules, __pycache__, .claude-flow metrics)

## Cloudflare Durable Object Debugging

- DO logs: `wrangler tail` (live) or Cloudflare dashboard → Workers → Logs
- DO state inspection: stub.fetch('http://internal/status')
- Common issue: DO hibernation loses in-memory state — always persist to `this.ctx.storage`
- WebSocket connections survive hibernation via hibernation API
