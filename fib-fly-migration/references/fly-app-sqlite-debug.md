# Remote debugging of Fly apps backed by SQLite

Recipe for inspecting and repairing a deployed Fly app's persisted state (provider connections, settings, health flags) when the dashboard is login-gated and there is no admin CLI on the production image.

## Procedure

1. **Read-only probe first.** Upload a probe script, run it read-only, and dump schema + rows before deciding anything:
   ```
   flyctl ssh sftp put C:/path/probe.mjs /tmp/probe.mjs -a <app>
   flyctl ssh console -a <app> -C "node /tmp/probe.mjs"
   ```
   In the script: `const require = createRequire("/app/package.json"); const Database = require("better-sqlite3"); const db = new Database("/data/<db>.sqlite", { readonly: true });`
2. **Decide the fix, write it as a second script** that opens the DB read-write, does the minimal UPDATE/INSERT, prints row-level verification (prefix/length of secrets, never values), and closes.
3. **Restart the machine after every write.** `flyctl machine restart <id> -a <app>` — servers cache connection/config rows in memory, and per-machine runtime state (circuit breakers, cooldowns) lives in the process; a restart reloads both. Verify health check returns to passing before testing.
4. **Verify at the highest honest level:** exercise the real request path (internal `/v1/...` with a key read inside the machine, never printed) AND read the app logs for the success line (e.g. `succeeded (…, 0 fallbacks)` with usage accounting).

## Pitfalls

- **Native Windows tools do not translate MSYS paths.** `flyctl` is a native binary: `sftp put /c/Users/...` fails with 'cannot find the path'. Pass `C:/Users/...` style paths to flyctl (bash redirects like `printf x > "C:/..."` work fine).
- **Quoting through `fly ssh console -C` is brittle** — nested quotes for `-e "..."` node one-liners fail with 'server rejected the command'. Always upload a .mjs file and run `node /tmp/x.mjs` instead.
- **Terminal test statuses are sticky gates.** Statuses like `expired`/`banned`/`credits_exhausted` exclude a connection from credential selection even when the stored key is valid; if the runtime state contradicts the DB, reset status + clear the per-key health block and retest. Also probe upstream directly with the decrypted key before blaming selection logic.
- **The dashboard is not a backdoor.** Apps with `requireLogin=true` + a bcrypt password hash cannot be driven via their own admin API without the password — edit the DB behind it instead (above), or ask the owner. Never guess credentials.
- **WAL files are normal** (`-wal`/`-shm` alongside the .sqlite). A committed write is visible to new connections; the read-back inside the same script is the proof the write landed.

## OmniRoute specifics (omniroute-memory)

- State: `/data/storage.sqlite`. Tables that matter: `provider_connections` (api_key, test_status, proxy_enabled, provider_specific_data JSON), `api_keys` (for internal-call testing), `upstream_proxy_config` (per-provider cliproxyapi fallback rows).
- Credential encryption: `enc:v1:<iv_hex>:<ct_hex>:<tag_hex>` AES-256-GCM, key = scrypt(STORAGE_ENCRYPTION_KEY env, static salt `omniroute-field-encryption-v1`, 32). Encrypt/decrypt with the same parameters the CLI uses; validate round-trip on the machine.
- `proxy_enabled=1` on a connection with an empty proxy registry routes egress to the CLIProxyAPI fallback on loopback:8317 — a dev-machine-only service. On a container without it, every upstream call fails ECONNREFUSED; set `proxy_enabled=0` for that connection rather than disabling proxy support globally.
- An e2e probe script can read an API key from `api_keys` and POST to `http://127.0.0.1:20128/v1/chat/completions` on-box — tests the full routing stack without ever printing the key.
- `fly ssh console` env ≠ guaranteed app-env mirror for secrets set via deploy; check `process.env` inside the console process before assuming a secret exists.