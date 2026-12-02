# React UI Architecture (Vite + Tailwind)

**Date:** 2026-07-20
**Session:** Trading dashboard UI build

## Overview

New React SPA built with Vite + Tailwind CSS v4 for the trading dashboard. Runs on port 5173 during development, proxies API calls to Fib Station on port 5000.

## Files Created

- `ui/package.json` — React 18, Vite 6, Tailwind v4, Zustand, React Router
- `ui/vite.config.ts` — Dev server + proxy to port 5000
- `ui/index.html` — Entry point with Inter + JetBrains Mono fonts
- `ui/src/main.tsx` — React root
- `ui/src/App.tsx` — Router setup
- `ui/src/index.css` — Tailwind imports + theme tokens
- `ui/src/store/useStore.ts` — Zustand state (positions, orders, chat, orderbook)
- `ui/src/hooks/useWebSocket.ts` — WebSocket connection with reconnection
- `ui/src/components/Layout.tsx` — Shell with sidebar + header
- `ui/src/components/Header.tsx` — Clock + equity display
- `ui/src/components/Sidebar.tsx` — Navigation
- `ui/src/components/PositionGrid.tsx` — Live positions table
- `ui/src/components/Orderbook.tsx` — Bid/ask depth with size bars
- `ui/src/components/ChatPanel.tsx` — Telegram + CLI chat
- `ui/src/components/TopGainers.tsx` — Top 10 movers
- `ui/src/pages/Dashboard.tsx` — Main layout

## Design Tokens

```css
@theme {
  --font-sans: 'Inter', system-ui, sans-serif;
  --font-mono: 'JetBrains Mono', monospace;
  --color-accent: #22c55e;
  --color-danger: #ef4444;
  --color-surface: #18181b;
  --color-surface-elevated: #27272a;
}
```

## State Management

Zustand store with localStorage persistence:
```typescript
const saved = localStorage.getItem('fibstation_state')
const initial = saved ? JSON.parse(saved) : {}
export const useStore = create<FibState>((set) => ({
  // ... state
  setData: (data) => set(data),
  ...initial,
}))
```

## WebSocket Connection

Reconnects every 3 seconds on disconnect:
```typescript
ws.current.onclose = () => {
  reconnectTimeout.current = window.setTimeout(connect, 3000)
}
```

## Dev Server

```bash
cd ui && npm run dev
# Runs on http://localhost:5173
# Proxies /api → http://127.0.0.1:5000
# Proxies /ws → ws://127.0.0.1:5000
```

## Production Build

```bash
cd ui && npm run build
# Outputs to ui/dist/
# Serve from Fib Station on port 5000
```

## Pitfalls

1. **Vite proxy requires Fib Station running** — if port 5000 is down, API calls fail silently
2. **WebSocket URL must match server** — use `ws://127.0.0.1:5000/ws` not `ws://localhost:5000/ws`
3. **Tailwind v4 uses `@import "tailwindcss"`** — not `@tailwind` directives
4. **Font loading** — Google Fonts link in index.html, not in CSS
5. **localStorage quota** — 5MB limit, prune old data if chat messages grow large
