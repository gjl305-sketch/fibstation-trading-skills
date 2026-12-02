After sending, verify success in Telegram. Both text and voice arrive in the same chat, voice appears as an audio message with the filename specified in the upload.

### Stop Monitor Delivery Pattern

When `crypto-stop-monitor.py` detects positions approaching the -8% hard stop:

1. Check positions via Alpaca API
2. Identify warnings (P&L < -5% OR profit giveback pattern with meaningful losses)
3. Generate voice alert ONLY if P&L < -5% or significant profit giveback on positions that were previously +5%+

**Voice trigger conditions**:
- P&L < -5% (approaching -8% hard stop) → voice required
- Profit giveback where position was +5%+ previously → voice required  
- `GAVE BACK` with P&L between -1% and -2% (near breakeven) → text only, no voice needed

For example: UNIUSD at -0.44% showing "profits evaporating" does NOT trigger voice — it's a minor dip near entry price, not a significant risk event.