## Windows: docker compose -f path

MSYS/Git Bash paths like `/c/Users/germi/docker-compose-honcho.yml` can be mis-resolved by Docker Desktop as `C:\c\Users\...` → "file not found".

**Use:** `docker compose -f "C:/Users/germi/docker-compose-honcho.yml" up -d`

Same for validation: `docker compose -f "C:/Users/.../docker-compose.yml" config`