# Buzz Relay Community Bootstrap (issue #2312)

**Symptom:** A fresh `ghcr.io/block/buzz:main` relay passes health checks (Docker "healthy", HTTP 200 on `:3000`, all containers Up) but every `buzz-cli` command fails with:
```
relay_error 404: relay: no community is configured for this host
```

**Root cause:** The relay resolves the connection's `Host` header to a row in the `communities` Postgres table (host-binding seam, `tenant.rs::bind_community`). A fresh compose deploy does NOT pre-seed that table — `resolve_host` returns empty and fails closed. Bootstrap gap, not a config error.

## Fix

Seed a community row for the relay host using the relay's signing key pubkey.

### 1. Derive the relay signing key pubkey
```bash
pip install coincurve
python3 -c "
from coincurve import PublicKey
priv = bytes.fromhex('<BUZZ_RELAY_PRIVATE_KEY-from-.env>')
xonly = PublicKey.from_secret(priv).format(compressed=False)[1:33]
print(xonly.hex())
"
```

### 2. Upsert the community row
```bash
docker exec -i <db-container> sh -c 'psql -U buzz -d buzz'
```
```sql
UPDATE communities SET signing_key = decode('<relay-xonly-pubkey-hex>','hex') WHERE host='127.0.0.1:3000';
INSERT INTO communities (host, signing_key, created_at) VALUES ('localhost:3000', decode('<relay-xonly-pubkey-hex>','hex'), now()) ON CONFLICT DO NOTHING;
SELECT host, signing_key IS NOT NULL AS has_sig FROM communities;
```
Schema: `communities(id uuid, host varchar(255) UNIQUE(lower(host)), signing_key bytea, ...)`. Lookup on `lower(host)`; no `name` column.

### 3. Verify
```bash
export BUZZ_RELAY_URL=http://127.0.0.1:3000
export BUZZ_PRIVATE_KEY=<your-client-nostr-key>   # NOT the relay key
buzz channels list   # -> []  (was 404 before)
```

## Two different keys
- **`BUZZ_RELAY_PRIVATE_KEY`** (in `.env`) — relay operator signing key -> `communities.signing_key`.
- **`BUZZ_PRIVATE_KEY`** (env var, NOT in `.env`) — client identity; generate with any secp256k1 x-only keypair.
