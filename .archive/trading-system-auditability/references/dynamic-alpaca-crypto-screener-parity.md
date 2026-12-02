# Dynamic Alpaca Crypto Screener Parity

Use this pattern when Fib Station, automated desks, and market streams must agree on the broker-supported crypto universe.

## Canonical discovery

Query the broker asset catalog, not a copied ticker list:

```text
GET https://paper-api.alpaca.markets/v2/assets?asset_class=crypto&status=active
```

Keep only active, `tradable` assets whose `quote_currency` is USD. Normalize symbols to the broker pair form, such as `BASE/USD`, and deduplicate/sort them.

## Snapshot batching

Use the discovered catalog for the crypto snapshot endpoint. Batch symbols in bounded groups (50 worked for the tested Alpaca path), merge the returned `snapshots`, and fail closed when discovery or all snapshot batches return no usable data. Do not silently fall back to a stale copied list.

## UI and desk parity

The dashboard screener endpoint and every execution desk should consume the same discovery rule. The UI response should expose its source, universe count, canonical symbols, and ranked rows so parity can be checked without exposing credentials. Keep slash-form pairs through quote, bars, and chart routing; otherwise a newly listed pair may be misclassified as an equity.

## Stream cap

If the Alpaca crypto stream has a symbol cap, start with no fixed default list, then subscribe only the screener's current top-N rows. Verify the stream reports `live`, the expected symbol count, and no `degraded_reason`. Avoid subscribing a fixed seed list and then adding dynamic candidates; the combined set can exceed the cap.

## Verification checklist

- Both desk modules discover the same non-zero pair count.
- UI endpoint source identifies the broker asset catalog plus snapshots.
- UI ranked rows contain real current pairs, including pairs absent from the old list when available.
- Snapshot count is non-zero.
- Stream symbol count is within its cap and health has no degraded reason.
- Python compilation and browser JavaScript syntax checks pass.
- A targeted test failure caused only by missing test dependencies is reported as blocked, not as a code failure.
