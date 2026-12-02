# Daily Trade Stats API — Reference

## Endpoint

```
GET /api/brokers/alpaca/daily-stats
```

Returns today's trading performance: closed trades (FIFO-matched), open/unmatched positions, account snapshot.

## Response Shape

```json
{
  "date": "2026-06-05",
  "trades": [
    {
      "symbol": "AAPL",
      "entryPrice": 189.50,
      "exitPrice": 192.30,
      "quantity": 100,
      "pnl": 280.00,
      "side": "SELL",
      "createdAt": "2026-06-05T10:32:00Z"
    }
  ],
  "open": [
    {
      "symbol": "MSFT",
      "price": 425.10,
      "qty": 50
    }
  ],
  "stats": {
    "totalTrades": 5,
    "wins": 3,
    "losses": 2,
    "winRate": 60.0,
    "realizedPnl": 520.50,
    "unrealizedPnl": -30.25,
    "totalPnl": 490.25,
    "bestTrade": 280.00,
    "worstTrade": -120.50,
    "avgPnl": 104.10
  },
  "account": {
    "equity": 109936.58,
    "cash": -67152.32,
    "buyingPower": 71780.38
  }
}
```

## How Trades Are Matched

- **FIFO method**: Each sell order is matched against the earliest unmatched buy order for the same symbol.
- **Pairs are realized P&L**: `(exit_price - entry_price) * quantity`
- **Open buys**: Any buy orders with no matching sell remain as `open` entries (unrealized).
- **Only today's filled orders** are considered (filtered by `createdAt` starting with today's ISO date).

## Frontend Usage

The `/daily-stats` endpoint replaces all ticker/chart-based data fetching for a momentum scalping dashboard. The frontend calls it on mount and provides a refresh button. No symbol selector, no candle charts, no Fibonacci levels — just raw performance numbers.

## Implementation (Hono/Cloudflare Workers)

```typescript
app.get('/:broker/daily-stats', async (c) => {
  const portfolio = await service.getPortfolio();
  const orders = portfolio.orders;
  const positions = portfolio.positions;

  const todayStr = new Date().toISOString().split('T')[0];

  // Filter today's filled orders
  const todayFilled = orders.filter(o =>
    o.status === 'filled' && o.createdAt?.startsWith(todayStr)
  );

  // FIFO matching
  const buys = todayFilled.filter(o => o.side === 'buy');
  const sells = todayFilled.filter(o => o.side === 'sell');

  const buyMap = new Map<string, { qty: number; price: number }[]>();
  for (const b of buys) {
    const arr = buyMap.get(b.symbol) || [];
    arr.push({ qty: b.quantity, price: b.filledPrice ?? b.price ?? 0 });
    buyMap.set(b.symbol, arr);
  }

  const tradePairs = [];
  for (const s of sells) {
    const buysForSymbol = buyMap.get(s.symbol) || [];
    let remainingQty = s.quantity;
    const exitPrice = s.filledPrice ?? s.price ?? 0;
    while (remainingQty > 0.001 && buysForSymbol.length > 0) {
      const buy = buysForSymbol[0];
      const used = Math.min(remainingQty, buy.qty);
      const pnl = (exitPrice - buy.price) * used;
      tradePairs.push({ symbol: s.symbol, entryPrice: buy.price, exitPrice,
        quantity: used, pnl: Math.round(pnl * 100) / 100,
        side: 'SELL', createdAt: s.createdAt });
      remainingQty -= used;
      if (used >= buy.qty - 0.001) buysForSymbol.shift();
      else buy.qty -= used;
    }
  }

  // Stats computation...
  const totalRealizedPnl = tradePairs.reduce((sum, t) => sum + t.pnl, 0);
  const unrealizedPnl = positions.reduce((sum, p) => sum + p.pnl, 0);
  const wins = tradePairs.filter(t => t.pnl > 0).length;

  return c.json({
    date: todayStr,
    trades: tradePairs,
    open: [...buyMap.entries()].flatMap(([symbol, arr]) =>
      arr.map(b => ({ symbol, price: b.price, qty: b.qty }))),
    stats: { totalTrades: tradePairs.length, wins, losses: tradePairs.length - wins,
      winRate: ..., realizedPnl: ..., unrealizedPnl: ..., ... },
    account: { equity: portfolio.equity, cash: portfolio.cash, buyingPower: portfolio.buyingPower },
  });
});
```