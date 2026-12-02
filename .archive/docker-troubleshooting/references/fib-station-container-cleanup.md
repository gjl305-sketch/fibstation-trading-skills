# Fib-Station Container Cleanup Procedure

## Problem
When working with Fib-Station Docker containers, stopped or unused containers can accumulate over time, consuming disk space and potentially causing confusion during troubleshooting.

## Solution
Follow this procedure to clean up Fib-Station related Docker containers:

### 1. List All Fib-Station Containers
```bash
docker ps -a --filter "name=fib-station" --format "table {{.Names}}\t{{.Status}}\t{{.Image}}"
```

### 2. Stop Running Containers (if any)
```bash
# Stop specific containers
docker stop fib-station-main-fib-station-1 hermes-bridge-1 2>/dev/null || true

# Or stop all fib-station containers
docker ps -a --filter "name=fib-station" --format "{{.ID}}" | xargs -r docker stop
```

### 3. Remove Stopped Containers
```bash
# Remove specific containers
docker rm fib-station-main-fib-station-1 hermes-bridge-1 2>/dev/null || true

# Or remove all fib-station containers
docker ps -a --filter "name=fib-station" --format "{{.ID}}" | xargs -r docker rm -f
```

### 4. Verify Cleanup
```bash
docker ps -a | grep fib-station
# Should return no results if cleanup was successful
```

## Automation Script
Create a cleanup script for regular maintenance:

```bash
#!/bin/bash
# fib-station-cleanup.sh

echo "Stopping Fib-Station containers..."
docker ps -a --filter "name=fib-station" --format "{{.ID}}" | xargs -r docker stop

echo "Removing Fib-Station containers..."
docker ps -a --filter "name=fib-station" --format "{{.ID}}" | xargs -r docker rm -f

echo "Cleanup complete. Remaining containers:"
docker ps -a --filter "name=fib-station"
```

Save as `fib-station-cleanup.sh`, make executable with `chmod +x fib-station-cleanup.sh`, and run periodically.

## Prevention
To prevent accumulation in the future:
- Use `--rm` flag when running containers that should be temporary
- Implement container lifecycle management in your CI/CD pipelines
- Set up regular cleanup cron jobs