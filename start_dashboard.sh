#!/bin/bash

echo "=========================================="
echo "🚀 Starting Premium Dashboard Server"
echo "=========================================="

# Install dependencies
echo "Installing dependencies..."
pip install --user flask flask-cors

# Start the server
echo "Starting Flask server..."
python3 dashboard_server.py
