# Dashboard Design: Hard Rules & Best Practices

Captured from user corrections (2026-06-15). Follow these rules when building any dashboard — trading, fintech, analytics, or monitoring.

## Hard No's (User Will Reject)

| Don't Do | Instead Do |
|----------|------------|
| Purple gradients anywhere | Accent colors: green for positive, red for negative, blue for interactive |
| Glassmorphism (frosted glass, backdrop-blur) | Solid dark surfaces with subtle borders |
| Empty pages / placeholder sections | Every section populated with realistic mock data |
| Burnt sienna, neon, pastels | Near-black base, cool gray surfaces |
| Fake OS terminal aesthetic | Clean web UI with proper typography |
| Poetic / descriptive filler | Every pixel serves data — no decoration |

## Design System to Use

**Linear dark** (`#08090a` base) is the preferred foundation for dashboards. Adapt:

| Token | Trading Dashboard Value | Source |
|-------|------------------------|--------|
| Base background | `#08090a` | Linear deepest |
| Panel bg | `#0f1011` | Linear panel |
| Surface bg | `#191a1b` | Linear elevated |
| Primary text | `#f7f8f8` | Linear primary |
| Secondary text | `#d0d6e0` | Linear secondary |
| Muted text | `#8a8f98` | Linear tertiary |
| Price up | `#22c55e` (emerald green) | NOT Linear's indigo |
| Price down | `#ef4444` (red) | NOT purple |
| Interactive accent | `#3b82f6` (blue) | NOT Linear's #7170ff |
| Borders | `rgba(255,255,255,0.08)` | Linear's semi-transparent white |
| Font | `Inter` + `JetBrains Mono` | Linear's system |

## Every Dashboard Must Have

1. **Header bar** — Real-time clock, Day P&L, Total P&L, Account value, Buying Power
2. **Stats row** — Win rate, Avg hold time, Best scanner, with concrete numbers
3. **P&L chart** — Canvas-rendered sparkline with gradient fill, not an empty div
4. **Watchlist** — 5+ symbols with price, change %, up/down indicator. Auto-refresh simulation.
5. **Trades table** — 6+ rows: time, symbol, direction, entry, exit, size, P&L, status. Mix of winning/losing.
6. **Agent / system status** — Each agent with online dot, name, role, metrics
7. **Bar / distribution chart** — Last N trades as proportional green/red bars

## Animation Rules

- Acceptable: subtle price blink on change, chart line glow, clock ticking
- Not acceptable: fade-in transitions, loading spinners, skeleton screens, parallax
- All data appears immediately on load — no async fetch placeholders

## When Pairing with popular-web-designs Templates

- **Linear** — best for base layout, typography, spacing. Replace purple accent with green/red/blue.
- **Kraken / Sentry** — good for data density inspiration but never copy their purple/pink accents.
- **Coinbase / Revolut** — clean fintech patterns, adapt the color logic.
- **Stripe / Vercel** — NOT for dashboards (marketing landing designs).

## Verification Checklist

Before presenting a dashboard to the user:
- [ ] No purple elements in the design (accent, borders, headers, buttons)
- [ ] No glassmorphism (backdrop-filter, semi-transparent overlays on images)
- [ ] Every section has realistic data — no empty `<div>`, no "Loading...", no "Coming soon"
- [ ] Watchlist symbols have both price AND percentage change with ▲/▼ indicators
- [ ] Table has at least 6 rows with mixed P&L (some wins, some losses)
- [ ] Chart renders actual data points via Canvas/SVG (not a static image)
- [ ] Bar chart uses proportional heights, not equal bars
- [ ] Agent status shows real agent names with connection dots
- [ ] Clock shows current time — functional JS, not hardcoded
- [ ] All mock numbers are realistic (share prices, P&L amounts, account sizes)