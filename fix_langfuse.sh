#!/bin/bash
echo "╔════════════════════════════════════════════════════════════╗"
echo "║  Langfuse Fixer - Wipe & Restart                           ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo "⚠ WARNING: This will delete all local Langfuse data!"
echo "This is necessary to fix the 'Authentication failed' error."
echo ""
echo "Stopping services and removing volumes..."
sudo docker-compose -f docker-compose-langfuse.yml down -v
echo "Force removing volumes..."
sudo docker volume rm legoresume_langfuse-postgres-data || true
sudo docker volume rm legoresume_langfuse-clickhouse-data || true

echo ""
echo "Starting services fresh..."
sudo docker-compose -f docker-compose-langfuse.yml up -d

echo ""
echo "Waiting for health..."
echo -n "Waiting"
for i in {1..60}; do
    if curl -s http://localhost:3000/api/public/health > /dev/null 2>&1; then
        echo " ✓"
        echo ""
        echo "✅ Fixed! Open http://localhost:3000"
        exit 0
    fi
    echo -n "."
    sleep 5
done

echo ""
echo "❌ Still waiting. Check logs: sudo docker logs legoresume_langfuse-server_1"
