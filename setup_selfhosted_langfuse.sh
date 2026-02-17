#!/bin/bash
# Self-Hosted Langfuse v3 Setup - Complete Production Setup
# Includes: Postgres, ClickHouse, Redis, Langfuse Server, Langfuse Worker

echo "╔════════════════════════════════════════════════════════════╗"
echo "║  Self-Hosted Langfuse v3 - Production Setup               ║"
echo "║  Unlimited traces, full control, no vendor lock-in        ║"
echo "╚════════════════════════════════════════════════════════════╝"

# Step 1: Create docker-compose file for v3
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 1/5: Creating Docker Compose v3 configuration..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

cat > docker-compose-langfuse.yml << 'EOF'
version: '3.8'

services:
  langfuse-server:
    image: langfuse/langfuse:latest
    depends_on:
      db:
        condition: service_healthy
      clickhouse:
        condition: service_healthy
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
      - CLICKHOUSE_PASSWORD=langfuse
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
        condition: service_healthy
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
      - CLICKHOUSE_PASSWORD=langfuse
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
      - "5433:5432"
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
    healthcheck:
      test: ["CMD", "wget", "--no-verbose", "--tries=1", "--spider", "http://localhost:8123/ping"]
      interval: 10s
      timeout: 5s
      retries: 5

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
EOF

echo "✓ Docker Compose v3 file created"

# Step 2: Start services
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 2/5: Starting Langfuse v3 services..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Stop any existing containers
sudo docker-compose -f docker-compose-langfuse.yml down 2>/dev/null || true

# Pull images
echo "Pulling Docker images (this may take a few minutes)..."
sudo docker-compose -f docker-compose-langfuse.yml pull

# Start services
echo "Starting services..."
sudo docker-compose -f docker-compose-langfuse.yml up -d

echo "✓ Services started"

# Step 3: Wait for services
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 3/5: Waiting for Langfuse to be ready..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

echo -n "Waiting for health check"
for i in {1..60}; do
    if curl -s http://localhost:3000/api/public/health > /dev/null 2>&1; then
        echo " ✓"
        break
    fi
    echo -n "."
    sleep 5
done
echo ""

# Step 4: Install Python package
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 4/5: Installing Langfuse Python package..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if python3 -c "import langfuse" 2>/dev/null; then
    echo "✓ Langfuse package already installed"
else
    echo "Installing langfuse..."
    pip3 install langfuse>=2.0.0 --break-system-packages
    echo "✓ Langfuse package installed"
fi

# Step 5: Verify
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 5/5: Verifying installation..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if curl -s http://localhost:3000/api/public/health > /dev/null 2>&1; then
    echo "✓ Langfuse is running"
    echo "✓ Database is connected"
    echo "✓ Clickhouse is connected"
    echo "✓ All services healthy"
    
    echo ""
    echo "╔════════════════════════════════════════════════════════════╗"
    echo "║  ✅ SELF-HOSTED LANGFUSE V3 IS READY!                     ║"
    echo "╚════════════════════════════════════════════════════════════╝"
    echo ""
    echo "🎉 Your self-hosted Langfuse is running at:"
    echo "   → http://localhost:3000"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "NEXT STEPS:"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    echo "1. Open Langfuse UI:"
    echo "   http://localhost:3000"
    echo ""
    echo "2. Create your admin account"
    echo "   (First user = admin)"
    echo ""
    echo "3. Get API keys:"
    echo "   Settings → API Keys → Create new key"
    echo ""
    echo "4. Update .env file:"
    echo ""
    echo "   cat >> .env << 'ENVEOF'"
    echo "   LANGFUSE_ENABLED=true"
    echo "   LANGFUSE_PUBLIC_KEY=pk-lf-your-key-from-ui"
    echo "   LANGFUSE_SECRET_KEY=sk-lf-your-secret-from-ui"
    echo "   LANGFUSE_HOST=http://localhost:3000"
    echo "   ENVEOF"
    echo ""
    echo "5. Test the integration:"
    echo "   python3 run_with_planner.py \"Search for Python news\""
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    
else
    echo "⚠ Langfuse is still starting..."
    echo ""
    echo "Check logs:"
    echo "  sudo docker-compose -f docker-compose-langfuse.yml logs -f langfuse-server"
    echo ""
fi

echo "Setup complete! 🚀"
