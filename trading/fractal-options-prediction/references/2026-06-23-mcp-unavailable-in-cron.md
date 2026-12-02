# June 23, 2026 Cron Session - MCP Tool Unavailability

## Summary
During the scheduled 15-min cron job on June 23, MCP Alpaca tools were **not available**. This contradicts the skill documentation stating MCP tools ARE available in cron sessions (validated 2026-06-22).

## Observed Behavior
- `mcp_alpaca_get_option_chain` tool was not found in available tool list
- Available tools showed only core Hermes tools, no MCP Alpaca tools
- This is a regression from the 2026-06-22 session where MCP was confirmed working in cron

## Impact on Fractal Scan
- No live chain data could be fetched
- Cached data was stale (June 9-21 dates)
- Scan returned `[SILENT]` - no actionable setups

## Action Items
1. Add early detection for MCP tool availability at scan start
2. Fall through to cache processing immediately when MCP unavailable
3. Document that MCP availability can vary session-by-session even within cron context