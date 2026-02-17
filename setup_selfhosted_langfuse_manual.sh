#!/bin/bash
set -e

# Config
NETWORK_NAME="langfuse-net"
PG_VOL="langfuse-postgres-data"
CH_VOL="langfuse-clickhouse-data"

echo "Cleanup old containers..."
docker rm -f langfuse-server langfuse-worker langfuse-db langfuse-clickhouse langfuse-redis || true

echo "Creating Network..."
docker network create $NETWORK_NAME || true

echo "Creating Volumes..."
docker volume create $PG_VOL || true
docker volume create $CH_VOL || true

echo "Starting Postgres..."
docker run -d --name langfuse-db \
  --network $NETWORK_NAME \
  --restart always \
  -p 5433:5432 \
  -v $PG_VOL:/var/lib/postgresql/data \
  -e POSTGRES_USER=langfuse \
  -e POSTGRES_PASSWORD=langfuse \
  -e POSTGRES_DB=langfuse \
  postgres:15

echo "Starting ClickHouse..."
docker run -d --name langfuse-clickhouse \
  --network $NETWORK_NAME \
  --restart always \
  -p 8123:8123 \
  -p 9000:9000 \
  -v $CH_VOL:/var/lib/clickhouse \
  --security-opt seccomp=unconfined \
  -e CLICKHOUSE_DB=default \
  -e CLICKHOUSE_USER=default \
  -e CLICKHOUSE_PASSWORD=langfuse \
  -e CLICKHOUSE_DEFAULT_ACCESS_MANAGEMENT=1 \
  clickhouse/clickhouse-server:24

echo "Starting Redis..."
docker run -d --name langfuse-redis \
  --network $NETWORK_NAME \
  --restart always \
  -p 6379:6379 \
  redis:7

echo "Waiting for DBs to initialize (10s)..."
sleep 10

echo "Starting Langfuse Server (v2)..."
docker run -d --name langfuse-server \
  --network $NETWORK_NAME \
  --restart always \
  -p 3000:3000 \
  -e NODE_ENV=production \
  -e DATABASE_URL="postgresql://langfuse:langfuse@langfuse-db:5432/langfuse" \
  -e CLICKHOUSE_URL="http://langfuse-clickhouse:8123" \
  -e CLICKHOUSE_MIGRATION_URL="clickhouse://default:langfuse@langfuse-clickhouse:9000" \
  -e CLICKHOUSE_USER=default \
  -e CLICKHOUSE_PASSWORD=langfuse \
  -e REDIS_HOST=langfuse-redis \
  -e REDIS_PORT=6379 \
  -e NEXTAUTH_URL="http://localhost:3000" \
  -e NEXTAUTH_SECRET="mysecret-change-in-production" \
  -e SALT="mysalt-change-in-production" \
  -e ENCRYPTION_KEY="0000000000000000000000000000000000000000000000000000000000000000" \
  -e TELEMETRY_ENABLED=false \
  -e LANGFUSE_ENABLE_EXPERIMENTAL_FEATURES=true \
  -e LANGFUSE_INIT_USER_EMAIL="admin@langfuse.com" \
  -e LANGFUSE_INIT_USER_PASSWORD="password" \
  -e LANGFUSE_INIT_PROJECT_ID="default-project" \
  -e LANGFUSE_INIT_PROJECT_NAME="Default Project" \
  -e LANGFUSE_INIT_PROJECT_PUBLIC_KEY="pk-lf-1234567890" \
  -e LANGFUSE_INIT_PROJECT_SECRET_KEY="sk-lf-1234567890" \
  langfuse/langfuse:2

echo "Waiting for Langfuse Server to complete migrations and start (max 120s)..."
timeout 120s bash -c 'until curl -s http://localhost:3000/api/public/health | grep "OK"; do sleep 2; echo "Waiting for migrations..."; done'

if [ $? -ne 0 ]; then
    echo "Server failed to start. Check logs: docker logs langfuse-server"
    exit 1
fi

echo "Starting Langfuse Worker (v2)..."
docker run -d --name langfuse-worker \
  --network $NETWORK_NAME \
  --restart always \
  -e NODE_ENV=production \
  -e DATABASE_URL="postgresql://langfuse:langfuse@langfuse-db:5432/langfuse" \
  -e CLICKHOUSE_URL="http://langfuse-clickhouse:8123" \
  -e CLICKHOUSE_MIGRATION_URL="clickhouse://default:langfuse@langfuse-clickhouse:9000" \
  -e CLICKHOUSE_USER=default \
  -e CLICKHOUSE_PASSWORD=langfuse \
  -e REDIS_HOST=langfuse-redis \
  -e REDIS_PORT=6379 \
  -e NEXTAUTH_SECRET="mysecret-change-in-production" \
  -e SALT="mysalt-change-in-production" \
  -e ENCRYPTION_KEY="0000000000000000000000000000000000000000000000000000000000000000" \
  -e TELEMETRY_ENABLED=false \
  langfuse/langfuse:2 node dist/worker.js

echo "Langfuse is running at http://localhost:3000"
echo "Login: admin@langfuse.com / password"
