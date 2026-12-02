# Desktop App Slowness — SQLite state.db Bloat (2026-07-21)

## Symptom
Hermes desktop app is slow to start, slow to respond, or consumes excessive RAM.

## Root Cause
The root `state.db` (SQLite) grows unbounded as sessions and messages accumulate.

## Measurements (before cleanup)
- `state.db`: 3.4 GB (871,141 pages, 42.5% free = 1.4 GB reclaimable)
- `sessions/`: 1.5 GB (2,984 request_dump JSON files)
- `chrome-debug/`: 674 MB (browser cache)
- `archive/ledger/`: 3.0 GB (7 old daily SQLite rotations)
- `trade_log/ledger.sqlite3-wal`: 610 MB (uncheckpointed WAL)
- `hermes-agent/.venv`: 115 MB (stale duplicate venv)

## Cleanup Actions
1. **state.db VACUUM**: `PRAGMA wal_checkpoint(TRUNCATE)` + `VACUUM` → 3.4 GB → 1.96 GB
2. **sessions/**: Pruned files older than 7 days → 1.5 GB → 28 MB
3. **chrome-debug/**: Deleted entirely → 674 MB freed
4. **archive/ledger/**: Pruned rotations older than 3 days → 3.0 GB → 1.7 GB
5. **trade_log/ledger.sqlite3-wal**: Checkpointed → 610 MB → 0
6. **hermes-agent/.venv**: Removed (older Python 3.13 venv, venv with 0.19.0 is active) → 115 MB freed
7. **backups/**: Removed old backups (>7 days) → 130 MB freed
8. **pip cache**: Purged → 530 MB freed

## Total Recovered: ~6.5 GB

## Diagnostic Script
```python
import sqlite3, os
db_path = os.path.expanduser("~/AppData/Local/hermes/state.db")
print(f"size: {os.path.getsize(db_path)/1024/1024:.1f} MB")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()
cursor.execute("PRAGMA page_count")
pages = cursor.fetchone()[0]
cursor.execute("PRAGMA freelist_count")
free = cursor.fetchone()[0]
print(f"pages: {pages}, free: {free} ({free/pages*100:.1f}%)")
conn.close()
```

## Fix Script
```python
import sqlite3
conn = sqlite3.connect(db_path)
conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
conn.execute("VACUUM")
conn.close()
```

## Prevention
Schedule monthly disk hygiene:
- VACUUM state.db
- Prune sessions/ older than 7 days
- Prune archive/ledger/ older than 3 days
- Delete chrome-debug/ cache
- Purge pip/npm caches
