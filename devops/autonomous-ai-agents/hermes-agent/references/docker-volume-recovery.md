# Docker Volume Recovery After WSL Distro Deletion

## Symptom

Containers fail to start with:
```
failed to mount local volume: mount /run/desktop/mnt/host/wsl/docker-desktop-bind-mounts/...: no such file or directory
```

Or: Docker Compose services show `Exited (255)` immediately after `Created` / `Starting`.

## Root Cause

Docker volumes created under WSL (e.g., Docker Desktop with WSL2 backend) may use bind-mount paths within the WSL distro filesystem. When the WSL distro is deleted (`wsl --unregister <Distro>`), those paths vanish. The Docker volume still exists in Docker's metadata but its source is gone.

## Diagnosis

```bash
# List volumes - note any hanging
docker volume ls

# Inspect the problematic volume
docker volume inspect <volume_name>
# Look at "Mountpoint" - if it contains WSL paths, it's orphaned

# Check which containers use it
docker ps -a --filter volume=<volume_name>

# Check container exit reason
docker logs --tail 30 <container_name>
```

## Recovery Procedure

### 1. Stop and remove all containers using the volume
```bash
# Find all containers (running and stopped) on the compose project
docker-compose -f /path/to/docker-compose.yml down

# If compose down fails (e.g., project not found), target by name:
docker stop <container1> <container2> <container3>
docker rm <container1> <container2> <container3>
```

### 2. Remove the orphaned volume
```bash
docker volume rm <volume_name>
# If "volume is in use" error, ensure ALL containers using it are removed first
```

### 3. Recreate the volume
```bash
docker volume create <volume_name>
```

### 4. Start fresh
```bash
docker-compose -f /path/to/docker-compose.yml up -d
```

### 5. Verify
```bash
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
docker logs --tail 10 <service_name>
# For API services, hit the health endpoint:
curl -s http://localhost:<port>/health
```

## Prevention

- When migrating away from WSL: `docker volume ls` → note all volumes → `docker volume inspect` each one → check Mountpoint for WSL paths → export/backup data before distro deletion
- For critical data, use named volumes (not bind-mounts) so Docker manages the storage location
- After WSL migration, always validate compose files before starting: `docker-compose -f <file> config`

## Specific Cases

### tiktoken_cache volume (Honcho)
The `honcho_tiktoken_cache` volume is a **cache** — it's safe to recreate from scratch. No data loss.

### pgvector/pgdata volume (Honcho)
The `honcho_pgdata` volume holds actual database data. **Do not delete** unless you have a backup or can afford to lose the data. If this volume is orphaned, the database needs to be re-seeded from the cloud instance.

### redis-data volume (Honcho)
Redis data for Honcho is ephemeral cache. Safe to recreate.
