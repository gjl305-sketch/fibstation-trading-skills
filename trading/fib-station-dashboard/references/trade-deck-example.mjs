/** Trade Deck — ambient dock widget (reference example).
 *  Mirrors the Fib Station Agent Command Deck in a 44-col TUI ambient dock.
 *  Endpoints consumed: /api/hermes/account, /positions, /stats, /agents, /trades
 *  Uses AbortSignal.timeout(6000) for graceful degradation on Fib Station downtime.
 *  Polling interval: 15s via React.useEffect + setInterval.
 *
 *  MSYS bug note: `node -c /c/Users/.../file.mjs` fails because MSYS
 *  translates /c/ to /c/c/. Use this to verify instead:
 *    node --input-type=module -e "import('file:///C:/Users/.../file.mjs')"
 *
 *  Created: 2026-07-26. Location: ~/.hermes/tui-widgets/trade-deck.mjs
 */
export default function register(sdk) {
  const { Box, Text, Dialog, React, defineWidgetApp, h } = sdk

  const REFRESH = 15000 // 15 s

  function fmt$(v) { return v == null ? '—' : '$' + Number(v).toLocaleString('en-US', {minimumFractionDigits: 0, maximumFractionDigits: 0}) }
  function fmtPct(v) { return v == null ? '—' : (v * 100).toFixed(1) + '%' }
  function fmtPnl(v) { return v == null ? '  —' : (v >= 0 ? '+' : '-') + '$' + Math.abs(v).toFixed(0) }
  function padR(s, w) { const x = String(s); return x.length >= w ? x.slice(0, w) : ' '.repeat(w - x.length) + x }

  async function fetchJSON(path) {
    try {
      const r = await fetch(path, { signal: AbortSignal.timeout(6000) })
      if (!r.ok) return null
      return await r.json()
    } catch { return null }
  }

  async function fetchAll() {
    const [acct, pos, stats, agents, trades] = await Promise.all([
      fetchJSON('/account'), fetchJSON('/positions'), fetchJSON('/stats'),
      fetchJSON('/agents'), fetchJSON('/trades?limit=8'),
    ])
    const posArr = Array.isArray(pos) ? pos : []
    const agentArr = Array.isArray(agents?.agents) ? agents.agents : Array.isArray(agents) ? agents : []
    const tradeArr = Array.isArray(trades) ? trades : (trades?.trades ?? [])
    return {
      live: acct != null,
      equity: acct?.equity ?? null,
      dayPnl: (acct?.equity != null && acct?.last_equity != null) ? acct.equity - acct.last_equity : null,
      positions: posArr,
      winRate: stats?.win_rate ?? null,
      totalPnl: stats?.total_pnl ?? null,
      wins: stats?.wins ?? 0, losses: stats?.losses ?? 0,
      totalTr: stats?.total_trades ?? 0,
      openTr: stats?.open_trades ?? 0,
      agents: agentArr,
      trades: tradeArr,
    }
  }

  function Face({ t }) {
    const [data, setData] = React.useState(null)
    const [now, setNow] = React.useState(new Date())

    React.useEffect(() => {
      let alive = true
      async function tick() {
        try { const d = await fetchAll(); if (alive) setData(d) } catch { if (alive) setData(prev => prev || { live: false }) }
        if (alive) setNow(new Date())
      }
      tick()
      const id = setInterval(tick, REFRESH)
      return () => { alive = false; clearInterval(id) }
    }, [])

    if (!data) return h(Dialog, { width: 44 }, h(Text, { color: t.color.muted }, 'LOADING TRADE DECK...'))

    const ct = now.toLocaleTimeString('en-GB', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit', timeZone: 'America/Chicago' })
    const hdrDot = data.live ? '●' : '○'

    const eqStr = padR(fmt$(data.equity), 10)
    const pnlStr = padR(fmtPnl(data.dayPnl), 8)
    const wrStr = padR(fmtPct(data.winRate), 7)
    const trStr = padR(String(data.totalTr) + 'T', 6)

    const agentPills = data.agents.slice(0, 4).map(a => {
      const name = (a.name || a.id || '?').slice(0, 6)
      const running = (a.runtimeState?.state === 'running' || a.status === 'Running')
      return h(Text, { color: running ? t.color.ok : t.color.muted }, (running ? '●' : '○') + name)
    })

    const ticks = (data.positions || []).map(p => {
      const sym = p.symbol || '?'
      const pl = parseFloat(p.unrealized_pl) || 0
      return h(Text, { color: pl >= 0 ? t.color.ok : t.color.error }, sym + (pl >= 0 ? '+' : '') + pl.toFixed(0))
    }).slice(0, 5)

    const lastTrade = data.trades[0]
    const lastTrStr = lastTrade ? 'LAST ' + (lastTrade.symbol || lastTrade.ticker || '?') + ' ' + fmtPnl(lastTrade.pnl ?? lastTrade.realized_pl ?? null) : '—'

    return h(Dialog, { width: 44 },
      h(Box, { flexDirection: 'column', rowGap: 0 },
        h(Text, { bold: true, color: t.color.label }, 'FIBOAGENT DECK' + hdrDot + ' ' + ct),
        h(Text, { color: t.color.muted }, '────────────────────────────────────────────'),
        h(Text, { color: t.color.text }, 'EQ ' + eqStr + ' PnL ' + pnlStr + ' WR ' + wrStr + ' ' + trStr),
        h(Text, { color: t.color.muted }, 'TOT ' + fmtPnl(data.totalPnl) + '  OPEN ' + String(data.openTr) + '  ' + data.wins + 'W ' + data.losses + 'L'),
        h(Box, { flexDirection: 'row', columnGap: 1 }, ...agentPills),
        h(Box, { flexDirection: 'row', columnGap: 1 }, ...ticks),
        h(Text, { color: t.color.muted }, lastTrStr),
      )
    )
  }

  defineWidgetApp({
    id: 'trade-deck',
    help: 'live trade deck from the Fib Station — equity, positions, agents, trades',
    mode: 'ambient',
    init: () => ({}),
    reduce: (state, { ch, key }) => (key.escape || ch === 'q' ? null : state),
    render: ({ t }) => h(Dialog, { width: 44 }, h(Face, { t })),
  })
}