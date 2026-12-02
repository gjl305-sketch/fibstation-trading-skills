# futu SDK OpenD Connection Patterns

Reference for connecting to Moomoo OpenD gateway (localhost:11111) using the futu Python SDK.

## Connection Timeout Wrapper

The futu SDK has internal retry logic that blocks for 40+ seconds on connection failure. Use a thread-based timeout to prevent hanging:

```python
import threading
import logging

logger = logging.getLogger(__name__)

def connect_with_timeout(self) -> bool:
    """Connect to OpenD gateway with 10-second timeout."""
    result = {
        'success': False,
        'quote_ctx': None,
        'trade_ctx': None,
        'error': None
    }
    
    def try_connect():
        try:
            from futu import OpenQuoteContext, OpenSecTradeContext, TrdMarket, TrdEnv
            
            # Quote context (market data)
            logger.info(f"Connecting quote context to {self.host}:{self.port}")
            quote_ctx = OpenQuoteContext(host=self.host, port=self.port)
            ret, data = quote_ctx.get_global_state()
            if ret != 0:
                try:
                    quote_ctx.close()
                except:
                    pass
                result['error'] = f"Quote context test failed: {ret}, {data}"
                return
            logger.info("Quote context connected")
            
            # Trade context (paper trading)
            logger.info(f"Connecting trade context to {self.host}:{self.port}")
            trade_ctx = OpenSecTradeContext(
                filter_trdmarket=TrdMarket.NONE,
                host=self.host,
                port=self.port,
            )
            trade_ctx.set_trd_env(TrdEnv.SIMULATE)
            logger.info("Trade context connected")
            
            result['success'] = True
            result['quote_ctx'] = quote_ctx
            result['trade_ctx'] = trade_ctx
            
        except ImportError:
            result['error'] = "futu SDK not installed. Run: pip install futu-api"
        except Exception as e:
            result['error'] = str(e)
    
    thread = threading.Thread(target=try_connect, daemon=True)
    thread.start()
    thread.join(timeout=10.0)
    
    if thread.is_alive():
        logger.error("Connection attempt timed out after 10 seconds")
        return False
    
    if result['success']:
        self.quote_ctx = result['quote_ctx']
        self.trade_ctx = result['trade_ctx']
        self._connected = True
        logger.info(f"Connected to Moomoo OpenD at {self.host}:{self.port}")
        return True
    else:
        logger.error(f"Failed to connect to Moomoo OpenD: {result.get('error', 'Unknown error')}")
        return False
```

## Graceful Degradation

When Moomoo OpenD is unavailable, log a warning and skip the account. The cascade scheduler continues with available accounts:

```python
def _init_daemons(self):
    """Initialize account daemons, skipping those that fail to connect."""
    for account_id in self.accounts:
        try:
            if account_id == "moomoo":
                from shared.brokers.moomoo_api import MoomooAPI
                broker = MoomooAPI(account_id)
                # Test connection before adding
                if not broker.connect():
                    logger.warning(f"⚠️  {account_id}: Moomoo OpenD connection failed, skipping")
                    continue
                broker.disconnect()  # Will reconnect when needed
            else:
                from shared.brokers.alpaca_api import AlpacaAPI
                broker = AlpacaAPI(account_id)
            
            daemon = AccountDaemon(account_id, broker, self.notifier)
            self.daemons[account_id] = daemon
            logger.info(f"✅ Initialized {account_id}")
        except Exception as e:
            logger.warning(f"⚠️  {account_id}: {e}, skipping")
    
    if not self.daemons:
        logger.error("❌ No accounts initialized successfully")
    else:
        logger.info(f"📊 {len(self.daemons)} account(s) ready: {list(self.daemons.keys())}")
```

## Symbol Format

Moomoo uses `US.AAPL` format. Strip the `US.` prefix when storing in internal state:

```python
symbol = symbol.replace("US.", "")  # US.AAPL -> AAPL
```

## Market Data Functions

### Pre-market rank
```python
from futu import OpenQuoteContext, RET_OK
ctx = OpenQuoteContext(host='127.0.0.1', port=11111)
ret, data = ctx.get_us_pre_market_rank(count=10, sort_dir=1)  # 1 = descending
ctx.close()
# Returns: security, pre_market_price, pre_market_change_ratio, pre_market_volume, close_price
```

### After-hours rank
```python
ret, data = ctx.get_us_after_hours_rank(count=10, sort_dir=1)
# Returns: security, after_hours_price, after_hours_change_ratio, after_hours_volume, close_price
```

### Period change rank (regular hours)
```python
from futu import Market
ret, data = ctx.get_period_change_rank(
    market=Market.US,
    period_type=1,  # 1 = 5 minutes
    count=10,
    sort_dir=1
)
# Returns: security, cur_price, change_rate_5min, volume, volume_ratio, market_cap
```

### Market snapshot (price data)
```python
ret, data = ctx.get_market_snapshot(['US.AAPL', 'US.TSLA'])
# Returns: security, last_price, open_price, high_price, low_price, prev_close_price, volume
# Also includes: pre_price, pre_volume, after_price, after_volume
```

## Rate Limits

- Market snapshot: up to 60 requests per 30 seconds
- Rank APIs: up to 60 requests per 30 seconds (first page only counts)
- Max 400 symbols per snapshot request

## Common Errors

### WSAECONNREFUSED
- **Cause**: OpenD gateway not running or wrong port
- **Fix**: Start Moomoo desktop app with OpenD enabled on port 11111

### Connection timeout
- **Cause**: futu SDK internal retry loop
- **Fix**: Use thread-based timeout wrapper (see above)

### Import error
- **Cause**: futu-api package not installed
- **Fix**: `pip install futu-api`
