# Daily P&L Infographic — Alpaca Data → SVG

Generates a visual trading infographic (SVG) with equity curve, win rate, and trade-by-trade P&L breakdown, delivered to Telegram.

## Data Sources (Alpaca MCP Tools)

Gather all 4 in parallel:

| Tool | What It Returns | Key Fields |
|------|----------------|------------|
| `get_account_info` | Portfolio snapshot | `equity`, `last_equity`, `buying_power`, `cash` |
| `get_all_positions` | Open positions | `symbol`, `qty`, `avg_entry_price`, `current_price`, `unrealized_intraday_pl`, `change_today` |
| `get_orders(status="closed", after=today)` | Filled orders | `symbol`, `filled_avg_price`, `filled_qty`, `side`, `filled_at` |
| `get_portfolio_history(start=today, timeframe="5Min", intraday_reporting="extended_hours")` | Equity curve | `timestamp[]`, `equity[]`, `profit_loss[]`, `base_value` |

## Key Metrics

### Day P&L
```python
day_pnl = portfolio_history["profit_loss"][-1]
day_pnl_pct = day_pnl / portfolio_history["base_value"] * 100
current_eq = portfolio_history["equity"][-1]
```

### Win Rate
```python
wins = sum(1 for t in trades if t["pnl"] > 0)
losses = sum(1 for t in trades if t["pnl"] <= 0)
win_rate = wins / (wins + losses) * 100
```

### Per-Trade P&L
Match buy/sell fills by symbol. For crypto scale-outs: `qty * (sell_price - avg_entry_price)`. For round trips: `qty * (sell - buy)`.

## SVG Layout (720×1000)

| Section | Y Range | Contents |
|---------|---------|----------|
| Title | 0–60 | Header + date |
| Market badge | 106–132 | Open/closed status |
| Big metrics | 160–260 | P&L, Portfolio, Trades (3 columns) |
| Equity chart | 280–520 | 5-min bar curve with gap annotations |
| Win rate | 540–610 | Progress bar + W/L counts |
| Trades | 630–870 | Per-trade rows |
| Footer | 880–920 | Attribution |
| Highlight | 920–970 | Biggest move of the day |

### Color Palette

| Element | Hex |
|---------|-----|
| Background | `#0d0e10` |
| Text | `#e4e5e7` |
| Muted | `#6b6e76` |
| Win | `#4ade80` bg `#0f2b1a` |
| Loss | `#f87171` bg `#2b0f0f` |
| Accent | `#60a5fa` |
| Dividers | `#1a1b1e` |

### Equity Curve

Plot `equity[]` as `<polyline>`. Map y: `chart_bottom - ((eq - min_eq) / range) * height`. Add gradient area fill and gap-up annotation (dashed line where equity jumps >$5000 in one bar).

## Delivery

```
MEDIA:C:\Users\germi\AppData\Local\hermes\cron\output\today-pnl-infographic.svg
```

Convert to PNG if SVG unreliable: `cairosvg.svg2png(url=svg, write_to=png, scale=2)`.

## Example Session (June 15, 2026)

- **P&L**: +$49,464 (+54.41%)
- **Portfolio**: $140,367 (start $90,903)
- **Trades**: 10 (9W · 1L · 90% WR)
- **Top Move**: CUPR $3.97→$12.47 (+214%) = +$33K

## Pitfalls

- Portfolio history `profit_loss` is vs yesterday's close, not midnight. Cross-check with `equity[-1] - equity[0]`.
- Order timestamps are UTC — convert to ET (-4h/-5h).
- `get_orders(limit=50)` may miss heavy days — paginate or use wider limit.
- SVG renders fine in Telegram/real browsers — Hermes browser tools may show blank due to file:// font restrictions. Use direct MEDIA delivery.
- Some Telegram clients don't render SVG (iOS Safari, some desktops) — fall back to PNG or HTML.