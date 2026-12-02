# Windows Chrome Crash Pattern (2026-06-05)

## Symptom

When running dogfood tests on Windows, `browser_navigate` to a fresh URL often fails with:

```
Auto-launch failed: Chrome exited early (exit code: 0) without writing DevToolsActivePort
(also tried parsing stderr) Chrome exited before providing DevTools URL (no stderr output from Chrome)
Hint: try passing --args "--no-sandbox" if Chrome crashes silently in your environment
```

## Root Cause

Auto-launched Chrome on Windows crashes silently. This is an **environment-specific issue** with Browserbase's auto-launched Chrome, not a bug in the browser tool itself.

## Workarounds (try in order)

1. **Wait 2-3 seconds and retry** — Chrome often self-relaunches on second attempt in the same session
2. **Switch to a different URL** — sometimes specific URLs (like `file://` with special characters) fail but others work
3. **Use static analysis fallback** (see `references/browser-fallback-curl-static-analysis.md`) — works for SPAs with discoverable API routes
4. **CDP interactive testing** (see `references/browser-fallback-cdp-interactive.md`) — full browser replacement using local Chrome headless

## Important: This is environmental, not a tool bug

Do NOT record "browser tools are broken on Windows" as a skill constraint. Instead:
- Document any workarounds used in the report's "Testing Notes" section
- The browser tool works fine in many cases on Windows
- The crash is intermittent and specific to the auto-launcher

## When to Skip Browser Testing

If after 2-3 retries the browser still fails, do NOT block the entire dogfood workflow. Switch to:
- Static analysis (curl + grep) for API routes, hardcoded data, security
- File-system inspection for build artifacts
- Direct backend probing (curl each endpoint)

Document what was NOT tested in the report.

## Real Example (2026-06-05 — Hermes Dashboard)

Session tested the Hermes Trading Dashboard at `http://localhost:8765`. First `browser_navigate` succeeded. Subsequent navigations to the same URL sometimes crashed. Workaround: waited and retried. Successfully tested:
- Nav items (Chat, Trading, Scanner, Charts, Polymarket, Vision, Settings)
- Chart tabs (TradingView, MACD+Vol, Vision Scan)
- Trade controls (SYM, Qty, BUY, SELL buttons)
- Chat input + Send
- Voice (TTS, STT, voice select)
- Tweaks panel
- Console errors (0)
- API endpoints (`/api/account`, `/api/scanner`, `/api/chat`, `/api/logs`)
