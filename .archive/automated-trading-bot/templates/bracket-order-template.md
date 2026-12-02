# Bracket Order Template

## Python — Alpaca MCP

```python
# Market buy with bracket (stop + take-profit)
mcp__alpaca__place_stock_order(
    symbol='AAPL',
    side='buy',
    qty=100,
    type='market',
    order_class='bracket',
    stop_loss_stop_price=entry_price * 0.94,      # 6% hard stop
    take_profit_limit_price=entry_price * 1.15    # 15% target
)

# Limit buy with bracket
mcp__alpaca__place_stock_order(
    symbol='AAPL',
    side='buy',
    qty=100,
    type='limit',
    limit_price=150.00,
    order_class='bracket',
    stop_loss_stop_price=141.00,
    take_profit_limit_price=172.50
)

# Short sell with bracket (reversed)
mcp__alpaca__place_stock_order(
    symbol='AAPL',
    side='sell',
    qty=100,
    type='market',
    order_class='bracket',
    stop_loss_stop_price=entry_price * 1.06,      # 6% stop above
    take_profit_limit_price=entry_price * 0.85    # 15% target below
)
```

## ATR-Based Bracket (germ-strategy)

```python
# ATR 3.0x stop, 3.5x trail
atr = get_atr(symbol)  # from 1-min bars
mcp__alpaca__place_stock_order(
    symbol=symbol,
    side='buy',
    qty=shares,
    type='market',
    order_class='bracket',
    stop_loss_stop_price=entry_price - (atr * 3.0),
    take_profit_limit_price=entry_price + (atr * 5.0)
)
```

## Rules
1. NEVER place naked orders — always bracket
2. Stop price must be < entry for longs, > entry for shorts
3. Take-profit optional but recommended
4. Use ATR 3.0x for sub-$5 stocks, fixed % for large caps
5. Cancel bracket before modifying position
