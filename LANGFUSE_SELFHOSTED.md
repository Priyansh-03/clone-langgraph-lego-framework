# Self-Hosted Langfuse v3 Setup Guide

Complete guide to run Langfuse v3 locally using Docker.

## Prerequisites

- Docker and Docker Compose installed

---

## Quick Start (One Command)

We've created an automated setup script for you:

```bash
./setup_selfhosted_langfuse.sh
```

This handles everything automatically!

---

## Manual Setup (Docker Compose)

If you prefer to set it up manually, use this configuration.

### 1. Create docker-compose.yml

```yaml
version: '3.8'

services:
  langfuse-server:
    image: langfuse/langfuse:latest
    depends_on:
      db:
        condition: service_healthy
      clickhouse:
        condition: service_started
      redis:
        condition: service_started
    ports:
      - "3000:3000"
    environment:
      - NODE_ENV=production
      - DATABASE_URL=postgresql://langfuse:langfuse@db:5432/langfuse
      - CLICKHOUSE_URL=http://clickhouse:8123
      - CLICKHOUSE_MIGRATION_URL=clickhouse://clickhouse:9000
      - CLICKHOUSE_USER=default
      - CLICKHOUSE_PASSWORD=
      - REDIS_HOST=redis
      - REDIS_PORT=6379
      - REDIS_AUTH=
      - NEXTAUTH_URL=http://localhost:3000
      - NEXTAUTH_SECRET=mysecret-change-in-production
      - SALT=mysalt-change-in-production
      - ENCRYPTION_KEY=0000000000000000000000000000000000000000000000000000000000000000
      - TELEMETRY_ENABLED=false
      - LANGFUSE_ENABLE_EXPERIMENTAL_FEATURES=true
    healthcheck:
      test: ["CMD-SHELL", "curl -f http://localhost:3000/api/public/health || exit 1"]
      interval: 10s
      timeout: 5s
      retries: 20

  langfuse-worker:
    image: langfuse/langfuse:latest
    depends_on:
      db:
        condition: service_healthy
      clickhouse:
        condition: service_started
      redis:
        condition: service_started
      langfuse-server:
        condition: service_healthy
    command: node dist/worker.js
    environment:
      - NODE_ENV=production
      - DATABASE_URL=postgresql://langfuse:langfuse@db:5432/langfuse
      - CLICKHOUSE_URL=http://clickhouse:8123
      - CLICKHOUSE_MIGRATION_URL=clickhouse://clickhouse:9000
      - CLICKHOUSE_USER=default
      - CLICKHOUSE_PASSWORD=
      - REDIS_HOST=redis
      - REDIS_PORT=6379
      - REDIS_AUTH=
      - NEXTAUTH_SECRET=mysecret-change-in-production
      - SALT=mysalt-change-in-production
      - ENCRYPTION_KEY=0000000000000000000000000000000000000000000000000000000000000000
      - TELEMETRY_ENABLED=false

  db:
    image: postgres:15
    restart: always
    environment:
      - POSTGRES_USER=langfuse
      - POSTGRES_PASSWORD=langfuse
      - POSTGRES_DB=langfuse
    ports:
      - "5433:5432"  # Port 5433 to avoid conflicts
    volumes:
      - langfuse-postgres-data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U langfuse"]
      interval: 3s
      timeout: 3s
      retries: 10

  clickhouse:
    image: clickhouse/clickhouse-server:24
    restart: always
    environment:
      - CLICKHOUSE_DB=default
      - CLICKHOUSE_USER=default
      - CLICKHOUSE_DEFAULT_ACCESS_MANAGEMENT=1
    ports:
      - "8123:8123"
      - "9000:9000"
    volumes:
      - langfuse-clickhouse-data:/var/lib/clickhouse
    ulimits:
      nofile:
        soft: 262144
        hard: 262144

  redis:
    image: redis:7
    restart: always
    ports:
      - "6379:6379"

volumes:
  langfuse-postgres-data:
    driver: local
  langfuse-clickhouse-data:
    driver: local
```

 ### 2. Start Services

```bash
docker-compose up -d
```
