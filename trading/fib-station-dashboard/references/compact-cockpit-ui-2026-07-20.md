# Compact Cockpit UI Pattern — 4-Column Trading Dashboard

**Added 2026-07-20.** User explicitly rejected the canvas particle overlay
("naw thats trash, lets compress") and demanded a compact Linear-inspired
dark cockpit.

## Design Decisions

- **NO canvas particle overlays** — sparks/flames/coins/fireworks were deleted
- **NO audio feedback** — Web Audio API sine waves removed
- **NO mobile vibration patterns** — navigator.vibrate removed
- **NO glassmorphism / blurred panels** — flat dark surfaces only
- **NO glow shadows on buttons** — solid color blocks (green/red for buy/sell)
- **NO centered hero** — left-aligned, dense grid
- **NO padding waste** — main content has zero padding (was `p-4`, removed)

## Typography

- Body: Inter 11px
- Data: JetBrains Mono 10px
- Labels: 9px uppercase tracking-wider, color `var(--ink-muted)`
- Section headers: `px-1.5 py-0.5 mono text-[9px] tracking-wider` with bottom border

## Color System (CSS variables)

```css
:root {
  --bg-base: #08090a;
  --bg-surface: #0f1112;
  --bg-elevated: #181a1b;
  --border: #1e2021;
  --border-bright: #2a2d2e;
  --ink: #e4e4e7;
  --ink-dim: #a1a1aa;
  --ink-muted: #52525b;
  --green: #22c55e;
  --red: #ef4444;
  --amber: #f59e0b;
}
```

## Layout: 4-Column Grid

```
┌──────────┬──────────┬──────────┬──────────┐
│POSITIONS │  LADDER  │SIGNAL+   │   CHAT   │
│          │          │MOVERS    │          │
└──────────┴──────────┴──────────┴──────────┘
```

- Each panel: `col-span-3` of 12
- Panels separated by `gap-px` with `background: var(--border)` to create hairline dividers
- Inner background: `var(--bg-base)`
- Panel structure: section header (9px uppercase) + scrollable body

## Panel Patterns

### Position Grid (table)

```tsx
<table className="w-full mono text-[10px]">
  <thead style={{ color: 'var(--ink-muted)' }}>
    <tr>
      <th className="text-left px-1.5 py-1 font-normal">SYM</th>
      <th className="text-right px-1.5 py-1 font-normal">QTY</th>
      ...
    </tr>
  </thead>
  <tbody>
    {positions.map(p => (
      <tr key={p.symbol} style={{ borderTop: '1px solid var(--border)' }}>
        <td className="px-1.5 py-0.5 font-semibold">{p.symbol}</td>
        ...
      </tr>
    ))}
  </tbody>
</table>
```

- Row padding: `px-1.5 py-0.5` (tight)
- P&L color: `var(--green)` for positive, `var(--red)` for negative
- Empty state: `text-[10px] mono` with `var(--ink-muted)`

### Orderbook/Ladder

- 10 levels each side, asks reverse-sorted (highest at top)
- Size bars: absolute positioned `opacity-20` colored divs behind text
- Mid-price row: `borderTop + borderBottom: var(--border-bright)`, background `var(--bg-elevated)`
- Column headers: BID | SIZE | ASK with muted color

### Indicator Summary

- 3-column grid: BUY count | SIGNAL label | SELL count
- Signal label color: green for buy bias, red for sell bias, muted for neutral
- Score thresholds: >=3 strong buy, >=1 buy, <=-1 sell, <=-3 strong sell

### Buy/Sell Buttons

```tsx
<button className="py-1.5 mono text-[10px] font-semibold tracking-wider"
  style={{ background: 'var(--green)', color: '#000' }}>BUY</button>
<button className="py-1.5 mono text-[10px] font-semibold tracking-wider"
  style={{ background: 'var(--red)', color: '#000' }}>SELL</button>
```

- Solid color block (no gradient, no glow, no shadow)
- Black text on green/red for maximum contrast
- Full width within their column

## Order Entry Form

- Two side-by-side inputs: QTY + PRICE
- Placeholder text shows mid-price for price field
- Inputs: `bg: var(--bg-base)`, `border: 1px solid var(--border)`, no rounded corners

## Header Bar

- Height: 36px (h-9)
- Left: Brand + session label + clock
- Right: Equity + Cash + Day P&L + Position count
- Background: `var(--bg-surface)`, bottom border: `var(--border)`
- Day P&L color: green if >=0, red if <0

## Anti-Patterns to Avoid

- ❌ Canvas particles (sparks/flames/coins/fireworks)
- ❌ Audio feedback (Web Audio API tones)
- ❌ Mobile vibration patterns
- ❌ Emoji in UI (use text symbols or icon glyphs)
- ❌ Backdrop-blur glassmorphism on scrolling panels
- ❌ Glow shadows on buttons or panels
- ❌ Gradient meshes / animated blob backgrounds
- ❌ Centered hero with H1 over dark gradient
- ❌ Three equal feature cards in a row
- ❌ Padding > p-2 on main content
- ❌ Font sizes > 11px for body data

## Files (UI built in fib-station-main/ui/)

- `src/index.css` — CSS variables for color system
- `src/components/Header.tsx` — compact header with equity/cash/P&L
- `src/components/PositionGrid.tsx` — table-based positions list
- `src/components/TopGainers.tsx` — top 10 movers table
- `src/components/Orderbook.tsx` — Level 2 ladder with size bars
- `src/components/ExecutionPanel.tsx` — order entry with QTY/PRICE inputs
- `src/components/IndicatorSummary.tsx` — 3-column signal display
- `src/components/ChatPanel.tsx` — compact chat with source tags
- `src/components/Layout.tsx` — header-only shell (sidebar removed)
- `src/pages/Dashboard.tsx` — 4-column grid layout
