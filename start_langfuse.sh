#!/bin/bash
echo "Starting Langfuse Stack..."
docker-compose -f docker-compose-langfuse.yml up -d

echo "Waiting for services to be healthy..."
timeout 60s bash -c 'until curl -s http://localhost:3000/api/public/health | grep "OK"; do sleep 2; echo "Waiting for Langfuse Server..."; done'

if [ $? -eq 0 ]; then
    echo "Langfuse is running at http://localhost:3000"
else
    echo "Timed out waiting for Langfuse. Check logs with: docker compose -f docker-compose-langfuse.yml logs"
fi
