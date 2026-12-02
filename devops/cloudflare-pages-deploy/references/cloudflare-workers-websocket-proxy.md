# Cloudflare Workers — WebSocket Proxy Pattern

## When to Use This Reference

- Proxying external WebSocket connections (e.g. Alpaca, Binance) through a CF Worker to the browser
- Worker-to-Worker WebSocket relay patterns
- When the browser can't connect directly to an external WS (CORS, API key exposure, connection limits)

## Architecture

```
Browser (wsService) → CF Worker (/ws/endpoint) → External WS (Alpaca, Binance)
```

The Worker acts as a secure proxy:
- API keys stay server-side (never sent to browser)
- CORS handled by the Worker
- Single external connection shared across multiple browser clients (within CF's limits)

## WebSocketPair Pattern (Cloudflare Workers Native)

Cloudflare Workers support WebSocket upgrades via `WebSocketPair`:

```typescript
app.get('/ws/trade-updates', async (c) => {
  const upgrade = c.req.header('Upgrade');
  if (upgrade !== 'websocket') return c.text('Expected websocket', 426);

  // Extract auth from headers (NOT from query params — security)
  const apiKey = c.req.header('X-Alpaca-Key') ?? '';
  const secretKey = c.req.header('X-Alpaca-Secret') ?? '';

  // Create WebSocket pair
  const pair = new WebSocketPair();
  const [client, server] = [pair[0], pair[1]];

  // Start proxy (connects to external WS, relays messages)
  const proxy = new AlpacaWsProxy(
    { apiKey, secretKey, paperMode: true },
    'trade_updates'
  );
  proxy.start(server);

  // Return client side with 101 status
  return new Response(null, { status: 101, webSocket: client });
});
```

**Key points:**
- `WebSocketPair()` creates both sides — client goes to browser, server stays in Worker
- Return `new Response(null, { status: 101, webSocket: client })` to complete the upgrade
- The server side (`server`) is a standard `WebSocket` object — use `addEventListener('message', ...)` etc.
- Worker stays alive as long as the WebSocket connection is alive (no 30s CPU limit for WS)

## Proxy Class Pattern

```typescript
export class WsProxy {
  private externalWs: WebSocket | null = null;
  private clientWs: WebSocket | null = null;
  private isAlive = true;

  async start(clientWs: WebSocket): Promise<void> {
    this.clientWs = clientWs;
    this.isAlive = true;

    // Forward client messages to external
    this.clientWs.addEventListener('message', (event) => {
      this.externalWs?.send(event.data as string);
    });

    this.clientWs.addEventListener('close', () => {
      this.isAlive = false;
      this.externalWs?.close();
    });

    // Connect to external WS
    this.connectToExternal();
  }

  private connectToExternal(): void {
    this.externalWs = new WebSocket('wss://external-api.com/stream');

    this.externalWs.addEventListener('open', () => {
      // Authenticate, subscribe
      this.externalWs?.send(JSON.stringify({ action: 'auth', key: '...' }));
    });

    this.externalWs.addEventListener('message', (event) => {
      // Transform/relay to client
      this.sendToClient(JSON.parse(event.data as string));
    });

    this.externalWs.addEventListener('close', () => {
      if (this.isAlive) this.scheduleReconnect();
    });
  }

  private sendToClient(data: Record<string, unknown>): void {
    if (this.clientWs?.readyState === WebSocket.OPEN) {
      this.clientWs.send(JSON.stringify(data));
    }
  }
}
```

## Hono + WebSocketPair — CORS Handling

WebSocket connections don't use CORS in the traditional sense, but you may need to handle preflight or origin validation:

```typescript
// Validate origin before upgrade
app.get('/ws/*', async (c) => {
  const origin = c.req.header('Origin');
  const allowed = ['http://localhost:3000', 'https://your-domain.workers.dev'];
  if (origin && !allowed.includes(origin)) {
    return c.text('Forbidden', 403);
  }
  // ... proceed with WebSocket upgrade
});
```

## Authentication Patterns

**Header-based (recommended for WS):**
Browser sends auth via custom headers on the upgrade request:
```typescript
const apiKey = c.req.header('X-Alpaca-Key') ?? '';
const secretKey = c.req.header('X-Alpaca-Secret') ?? '';
```

**Message-based (after connect):**
Client sends auth message after WS opens:
```typescript
// Browser side
ws.onopen = () => {
  ws.send(JSON.stringify({ action: 'auth', key: apiKey, secret: secretKey }));
};
```

**Why headers are better for WS:** The upgrade request happens once. Auth via message requires the Worker to track auth state and reject messages until authenticated.

## Pitfalls

1. **Connection limits:** External APIs (e.g. Alpaca) limit connections per user (usually 1). If the Worker opens a connection and a standalone client also connects, one gets error 406.
2. **Worker lifecycle:** CF Workers stay alive for the WebSocket duration, but can be terminated by CF's runtime. Implement reconnection on both sides.
3. **Binary vs text frames:** Some external WS use binary frames (e.g. Alpaca paper trade updates). The Worker must handle both and relay appropriately.
4. **Multiple browser clients:** Each browser client gets its own Worker→External connection. CF doesn't multiplex WS connections across clients by default.
5. **`status: 101` is required:** The Response must have `status: 101` and the `webSocket` property. Any other status fails the upgrade.
6. **Auth via headers requires CORS preflight:** Custom headers on WebSocket upgrade requests may trigger CORS. Set up the Worker's CORS handling before the WS routes.

## hermes-trading Integration

- Proxy class: `api/src/services/alpacaWs.ts`
- Routes: `/ws/trade-updates`, `/ws/market-data`
- Frontend: `frontend/src/services/wsService.ts`
- Pattern: Dual WS connections (trade updates + market data) via separate proxy endpoints
