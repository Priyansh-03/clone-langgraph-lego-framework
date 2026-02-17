#!/bin/bash
# Start Web Server Script

cd "/home/priyanshsrivastava/Office/Programs/Agentic ai/langraph/lego resume"

# Check if port 8000 is already in use
if lsof -i :8000 >/dev/null 2>&1; then
    echo "⚠️  Port 8000 is already in use!"
    echo ""
    echo "Options:"
    echo "  1. Access the existing server at: http://localhost:8000"
    echo "  2. Kill the existing process and restart:"
    echo "     kill $(lsof -ti :8000)"
    echo "     python3 web/serve.py"
    echo ""
    read -p "Kill existing server and restart? (y/n): " answer
    if [ "$answer" = "y" ]; then
        echo "Stopping existing server..."
        kill $(lsof -ti :8000) 2>/dev/null
        sleep 2
        echo "Starting new server..."
        python3 web/serve.py
    else
        echo "Server already running at http://localhost:8000"
    fi
else
    echo "Starting web server..."
    python3 web/serve.py
fi



