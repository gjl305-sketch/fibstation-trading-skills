# "Add Sources" ≠ "Replace Infrastructure" (2026-07-31) — Workflow Correction

## Symptom
User said "we are not switching sources we are adding sources for verification and copilot" — I interpreted this as "replace Tradier with alpaca-2" instead of "add yfinance/AV/Moomoo alongside existing infrastructure".

## Root Cause
When the user asked about adding yfinance, Alpha Vantage, and Moomoo pre-market rank, I jumped to replacing the Tradier broker entirely instead of adding these as additional data verification sources alongside the existing Alpaca/Moomoo broker structure.

## The Correct Approach
- **Add sources** = keep existing broker streams/execution as-is, add new data endpoints for verification
- **Replace infrastructure** = remove one broker, add another (only when explicitly requested)

## What the User Actually Wanted
1. Keep existing Alpaca + Moomoo broker streams
2. Add yfinance WebSocket as a data source (not broker)
3. Add Alpha Vantage REST/WS as verification source
4. Add Moomoo pre-market rank as dynamic scanner
5. All of these feed into the SAME pipeline, not replace it

## Lesson
When user says "add X", check: is X a replacement for existing infrastructure, or an additional data source? If the user says "add" or "alongside" or "verification", it's additive — don't touch existing broker wiring.
