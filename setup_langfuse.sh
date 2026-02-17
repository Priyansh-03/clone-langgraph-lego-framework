#!/bin/bash
# Quick setup script for Langfuse integration testing

echo "=== Langfuse Integration Setup ==="
echo ""

# 1. Install langfuse (with proper pip command)
echo "Step 1: Installing langfuse..."
pip3 install langfuse>=2.0.0 --user
echo "✓ Langfuse installed"
echo ""

# 2. Check if Langfuse server is running
echo "Step 2: Checking Langfuse server..."
if curl -s http://localhost:3000 > /dev/null 2>&1; then
    echo "✓ Langfuse server is running at http://localhost:3000"
else
    echo "⚠ Langfuse server is NOT running!"
    echo ""
    echo "To start Langfuse (choose one option):"
    echo ""
    echo "Option 1 - Docker (recommended):"
    echo "  docker run -d -p 3000:3000 langfuse/langfuse"
    echo ""
    echo "Option 2 - Docker Compose:"
    echo "  git clone https://github.com/langfuse/langfuse.git"
    echo "  cd langfuse"
    echo "  docker-compose up -d"
    echo ""
    echo "Option 3 - Cloud (skip local setup):"
    echo "  Sign up at https://cloud.langfuse.com"
    echo "  Update LANGFUSE_HOST in .env to cloud URL"
    echo ""
fi
echo ""

# 3. Check .env configuration
echo "Step 3: Checking .env configuration..."
if [ -f .env ]; then
    if grep -q "LANGFUSE_PUBLIC_KEY" .env && grep -q "LANGFUSE_SECRET_KEY" .env; then
        echo "✓ .env file configured"
    else
        echo "⚠ .env file missing Langfuse credentials"
        echo "  Please add:"
        echo "    LANGFUSE_PUBLIC_KEY=pk-lf-..."
        echo "    LANGFUSE_SECRET_KEY=sk-lf-..."
        echo "    LANGFUSE_HOST=http://localhost:3000"
    fi
else
    echo "⚠ .env file not found"
    echo "  Run: cp .env.example .env"
    echo "  Then edit .env with your credentials"
fi
echo ""

# 4. Test without Langfuse (to verify basic functionality)
echo "Step 4: Testing basic functionality (without Langfuse)..."
echo "  Running with LANGFUSE_ENABLED=false..."
export LANGFUSE_ENABLED=false
python3 run_with_planner.py "Simple test" 2>&1 | head -20
echo ""

echo "=== Setup Complete ==="
echo ""
echo "Next steps:"
echo "1. Start Langfuse server (see options above)"
echo "2. Configure .env with your credentials"
echo "3. Run: python3 run_with_planner.py \"Your query\""
echo "4. Open http://localhost:3000 to view traces"
