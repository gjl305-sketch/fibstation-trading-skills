# Pre-Market Feed Divergence (BOATS vs NBBO)

## The Problem

Alpaca provides multiple data feeds for pre-market/overnight trading. These feeds can show dramatically different prices for the same stock at the same time, especially for thinly traded small caps.

- **BOATS feed** (`feed="overnight"`): Blue Ocean overnight ECN. Separate order book, often thin liquidity.
- **NBBO feed** (`feed="iex"` or `feed="sip"`): Consolidated tape from the regular market. Represents the broader market.
- **delayed_sip** (`feed="delayed_sip"`): During pre-market hours (4AM–9:30AM ET), this is the only feed that returns LIVE trade/quote data. The `iex` feed returns stale data from yesterday's regular close until the regular session opens.

## Feed Selection by Time of Day

| Time (ET) | Recommended Feed | Notes |
|-----------|-----------------|-------|
| 8PM–4AM (overnight) | `feed="overnight"` | Blue Ocean — thin, but the only game in town |
| 4AM–9:30AM (pre-market) | `feed="delayed_sip"` | Live pre-market trades. `feed="iex"` returns stale close data |
| 9:30AM–4PM (regular) | `feed="iex"` or omit | Standard NBBO consolidated |
| 4PM–8PM (after-hours) | `feed="delayed_sip"` | Live after-hours trades |

## Real Example: VERU on 2026-06-05

At ~5:00 AM ET (pre-market), VERU showed:

**BOATS (overnight):**
```
Latest trade: $4.50 (1,061 shares)
Bid: $4.44, Ask: $4.50
```
Gap from yesterday's close ($4.23): **+6.4%** — LOOKS LIKE A VALID GAP-UP

**delayed_sip (live pre-market):**
```
Latest trade: $3.77 (351 shares)
```
Change from yesterday's close ($4.23): **-10.6%** — ACTUALLY SELLING OFF

**iex (returns stale close):**
```
Latest trade: $4.23 (yesterday's close — stale, not current)
```

**Difference:** BOATS vs delayed_sip showed a $0.73 (19%) discrepancy in opposite directions.

## How to Cross-Reference

```python
# Step 1: Check BOATS (overnight ECN)
mcp_alpaca_get_stock_latest_trade(feed="overnight", symbols="VERU")
mcp_alpaca_get_stock_latest_quote(feed="overnight", symbols="VERU")

# Step 2: Check live pre-market (delayed_sip — use during 4AM-9:30AM)
mcp_alpaca_get_stock_latest_trade(feed="delayed_sip", symbols="VERU")

# Step 3: Check historical bars (shows pre-market bars from 4AM ET)
mcp_alpaca_get_stock_bars(symbols="VERU", timeframe="5Min", hours=2, sort="desc")
# First bar at 08:00 UTC shows the earliest pre-market action
```

## Pre-Market Bar Timing (Critical)

The `get_stock_bars()` API (no special feed needed) returns pre-market 5-minute bars starting at **08:00 UTC / 4:00 AM ET** — the very start of the regular pre-market session.

**VERU on 2026-06-05 first pre-market bar (4:00-4:05 AM ET):**
```
Open:  $4.00
High:  $4.64  ← THE SPIKE (peak of the move)
Low:   $3.68
Close: $4.42
Volume: 851,204 shares in 5 minutes  ← MASSIVE
```
The entry at 5:02 AM ET ($3.80) was buying the pullback from a spike that happened at 4:02 AM — a full hour earlier. The profit target at $4.44 was below the already-realized high of $4.64.

**⚠️ Rule of thumb:** In pre-market scanning cron jobs that run every 3 minutes, the first bar (4:00-4:05 AM ET) captures the entire initial momentum spike. If you didn't catch it in the first 15 minutes of pre-market, you may be chasing the pullback, not the breakout. Don't set profit targets above the already-seen pre-market high — the stock already rejected that level.

## General Rule

- **BOATS** shows what's trading on a single overnight ECN — can be manipulated by a few orders
- **NBBO** shows the broad market consensus
- **delayed_sip** is the correct feed for live pre-market trade data (4AM-9:30AM)
- When the two disagree: **favor delayed_sip** (live pre-market) over BOATS (overnight)
- BOATS data is useful for seeing if *any* pre-market activity exists, but delayed_sip determines the actual gap

## MCP Tool Reference for Pre-Market Scanning

| Goal | Tool | Feed Param |
|------|------|-----------|
| BOATS trades | `get_stock_latest_trade` | `feed="overnight"` |
| BOATS quotes | `get_stock_latest_quote` | `feed="overnight"` |
| Live pre-market trades | `get_stock_latest_trade` | `feed="delayed_sip"` |
| Live pre-market quotes | `get_stock_latest_quote` | `feed="delayed_sip"` |
| Stale close data (useless AM) | `get_stock_latest_trade` | `feed="iex"` or omit |
| Full snapshot | `get_stock_snapshot` | Omit (defaults to NBBO, stale AM) |
| Pre-market 5-min bars | `get_stock_bars` | Omit (returns bars from 4AM ET) |

## When to Use BOATS

BOATS is still useful for:
1. Checking if a stock has ANY pre-market activity at all (early AM, before NBBO data populates)
2. Getting a rough direction (up/down) even if the magnitude is unreliable
3. Spotting very early pre-market moves in stocks that are otherwise quiet

But always **confirm with delayed_sip** before placing a pre-market trade.