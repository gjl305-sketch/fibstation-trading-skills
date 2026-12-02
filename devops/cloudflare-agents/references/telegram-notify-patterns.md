# Telegram Notification Patterns for Cloudflare Workers

## Anti-Pattern: Spam from Cron Jobs

The `sendTelegramNotification()` function sends immediately with no deduplication. When called from a cron job (especially 1-min position monitors), it floods Telegram with repeated messages.

### Fix: Use sendTelegramNotificationOnce + Batching

```typescript
// BAD: sends every minute per position
for (const pos of positions) {
    if (concentration > 0.15) {
        await closePosition(pos);
        await sendTelegramNotification(env, `✂️ ${pos.symbol} trimmed`);
    }
}

// GOOD: batches all trims, dedupes hourly
const messages: string[] = [];
for (const pos of positions) {
    if (concentration > 0.15) {
        await closePosition(pos);
        messages.push(`✂️ ${pos.symbol} ${(concentration*100).toFixed(1)}%`);
    }
}
if (messages.length > 0) {
    await sendTelegramNotificationOnce(env, 'concentration-trim',
        messages.sort().join(','),
        `⚖️ Concentration trim (${messages.length}):\n` + messages.join('\n'),
        3600);
}
```

## Notification Rate Limit Guide

| Notification Type | Function | Dedupe Key | TTL |
|-------------------|----------|-----------|-----|
| Concentration trim | `Once` | `concentration-trim` | 3600 |
| Scale-out per symbol | `Once` | `scale-out:${symbol}` | 1800 |
| Momentum scan | `Once` | `cron-3min-stock` | 1800 |
| Daily recap | `Once` | `daily-recap` | 86400 |
| Manual trade | Direct | N/A | N/A |

## Key Rule

**Never call `sendTelegramNotification` from a cron job or automated loop.** Always use `sendTelegramNotificationOnce` with an appropriate dedupe key and TTL.
