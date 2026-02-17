#!/bin/bash
# Complete setup script - Installs everything and starts Langfuse
# Run with: ./complete_setup.sh

set -e  # Exit on any error

echo "╔════════════════════════════════════════════════════════════╗"
echo "║  Langfuse Integration - Complete Setup                    ║"
echo "║  This will install Docker, Langfuse, and all dependencies ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
    echo "⚠ Please run as normal user (not root/sudo)"
    echo "  The script will ask for sudo password when needed"
    exit 1
fi

# Step 1: Install Docker
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 1/6: Installing Docker..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if ! command -v docker &> /dev/null; then
    echo "Installing Docker..."
    sudo apt update
    sudo apt install -y docker.io docker-compose
    
    # Add user to docker group
    sudo usermod -aG docker $USER
    
    # Start docker service
    sudo systemctl start docker
    sudo systemctl enable docker
    
    echo "✓ Docker installed"
    echo ""
    echo "⚠ IMPORTANT: You've been added to the docker group."
    echo "   You need to log out and log back in for this to take effect."
    echo "   OR run: newgrp docker"
    echo ""
    read -p "Press Enter to continue (will use sudo for docker commands)..."
else
    echo "✓ Docker already installed"
fi

# Step 2: Install Python package
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 2/6: Installing Langfuse Python package..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if python3 -c "import langfuse" 2>/dev/null; then
    echo "✓ Langfuse package already installed"
else
    echo "Installing langfuse package..."
    pip3 install langfuse>=2.0.0 --break-system-packages
    echo "✓ Langfuse package installed"
fi

# Step 3: Create Docker Compose file
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 3/6: Creating Docker Compose configuration..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

cat > docker-compose-langfuse.yml << 'EOF'
version: '3.8'

services:
  langfuse-db:
    image: postgres:15
    container_name: langfuse-postgres
    environment:
      POSTGRES_USER: langfuse
      POSTGRES_PASSWORD: langfuse
      POSTGRES_DB: langfuse
    ports:
      - "5432:5432"
    volumes:
      - langfuse-db-data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U langfuse"]
      interval: 3s
      timeout: 3s
      retries: 10

  langfuse-server:
    image: langfuse/langfuse:latest
    container_name: langfuse-server
    depends_on:
      langfuse-db:
        condition: service_healthy
    ports:
      - "3000:3000"
    environment:
      DATABASE_URL: postgresql://langfuse:langfuse@langfuse-db:5432/langfuse
      NEXTAUTH_URL: http://localhost:3000
      NEXTAUTH_SECRET: mysecret
      SALT: mysalt
      ENCRYPTION_KEY: 0000000000000000000000000000000000000000000000000000000000000000
      TELEMETRY_ENABLED: "false"
    healthcheck:
      test: ["CMD-SHELL", "curl -f http://localhost:3000/api/public/health || exit 1"]
      interval: 10s
      timeout: 5s
      retries: 5

volumes:
  langfuse-db-data:
EOF

echo "✓ Docker Compose file created"

# Step 4: Start Langfuse
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 4/6: Starting Langfuse services..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Stop any existing containers
sudo docker-compose -f docker-compose-langfuse.yml down 2>/dev/null || true

# Start services
echo "Starting PostgreSQL and Langfuse..."
sudo docker-compose -f docker-compose-langfuse.yml up -d

echo "✓ Services started"

# Step 5: Wait for services
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 5/6: Waiting for Langfuse to be ready..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

echo -n "Waiting"
for i in {1..60}; do
    if curl -s http://localhost:3000/api/public/health > /dev/null 2>&1; then
        echo " ✓"
        break
    fi
    echo -n "."
    sleep 1
done
echo ""

# Step 6: Verify
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 6/6: Verifying installation..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Check if Langfuse is running
if curl -s http://localhost:3000/api/public/health > /dev/null 2>&1; then
    echo "✓ Langfuse is running"
    echo "✓ Database is connected"
    echo "✓ All services healthy"
    
    echo ""
    echo "╔════════════════════════════════════════════════════════════╗"
    echo "║  ✅ SETUP COMPLETE!                                        ║"
    echo "╚════════════════════════════════════════════════════════════╝"
    echo ""
    echo "🎉 Langfuse is ready at: http://localhost:3000"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "NEXT STEPS:"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    echo "1. Open Langfuse UI:"
    echo "   → http://localhost:3000"
    echo ""
    echo "2. Create your account (first user = admin)"
    echo ""
    echo "3. Get API keys:"
    echo "   → Click 'Settings' → 'API Keys'"
    echo "   → Click 'Create new key'"
    echo "   → Copy BOTH keys (public and secret)"
    echo ""
    echo "4. Update .env file:"
    echo "   Run this command (replace with your actual keys):"
    echo ""
    echo "   cat >> .env << 'ENVEOF'"
    echo "   LANGFUSE_ENABLED=true"
    echo "   LANGFUSE_PUBLIC_KEY=pk-lf-your-public-key-here"
    echo "   LANGFUSE_SECRET_KEY=sk-lf-your-secret-key-here"
    echo "   LANGFUSE_HOST=http://localhost:3000"
    echo "   ENVEOF"
    echo ""
    echo "5. Test the integration:"
    echo "   python3 run_with_planner.py \"Search for Python news\""
    echo ""
    echo "   Then check http://localhost:3000 → Traces tab"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "MANAGEMENT COMMANDS:"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    echo "Stop:    sudo docker-compose -f docker-compose-langfuse.yml stop"
    echo "Start:   sudo docker-compose -f docker-compose-langfuse.yml start"
    echo "Restart: sudo docker-compose -f docker-compose-langfuse.yml restart"
    echo "Logs:    sudo docker-compose -f docker-compose-langfuse.yml logs -f"
    echo "Status:  sudo docker-compose -f docker-compose-langfuse.yml ps"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    
    # Open browser automatically (optional)
    if command -v xdg-open &> /dev/null; then
        read -p "Open Langfuse in browser now? (y/n) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            xdg-open http://localhost:3000
        fi
    fi
    
else
    echo "⚠ Langfuse is still starting..."
    echo ""
    echo "Check logs with:"
    echo "  sudo docker-compose -f docker-compose-langfuse.yml logs -f"
    echo ""
    echo "Wait 1-2 minutes and try accessing:"
    echo "  http://localhost:3000"
fi

echo ""
echo "Setup script completed!"
