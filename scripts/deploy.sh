#!/bin/bash
# ============================================================
# EC2 Deployment Script for Multi-Agent Platform
# Ubuntu 22.04 LTS — t3.medium or better recommended
# Run as: bash deploy.sh
# ============================================================

set -euo pipefail
BLUE='\033[0;34m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
log() { echo -e "${BLUE}[$(date '+%H:%M:%S')] $1${NC}"; }
ok()  { echo -e "${GREEN}✓ $1${NC}"; }
warn(){ echo -e "${YELLOW}⚠ $1${NC}"; }
err() { echo -e "${RED}✗ $1${NC}"; exit 1; }

APP_DIR=/opt/multi-agent-platform
APP_USER=ubuntu

log "=== Multi-Agent Platform Deployment ==="
log "Target: $APP_DIR"

# ─── 1. System update ────────────────────────────────────────
log "Updating system packages..."
sudo apt-get update -qq
sudo apt-get upgrade -y -qq
sudo apt-get install -y -qq \
    python3.11 python3.11-venv python3-pip \
    nginx curl git build-essential \
    nodejs npm \
    jq htop lsof
ok "System packages installed"

# ─── 2. Install Ollama ───────────────────────────────────────
log "Installing Ollama..."
if ! command -v ollama &>/dev/null; then
    curl -fsSL https://ollama.ai/install.sh | sh
    sudo systemctl enable ollama
    sudo systemctl start ollama
    sleep 5
    ok "Ollama installed and started"
else
    ok "Ollama already installed"
fi

# Pull LLM model (this takes a while on first run)
log "Pulling LLaMA 3.2 model (this may take 5-15 minutes)..."
ollama pull llama3.2 || warn "Model pull failed — retry manually with: ollama pull llama3.2"
ok "LLM model ready"

# ─── 3. App directory ────────────────────────────────────────
log "Setting up application directory..."
sudo mkdir -p $APP_DIR
sudo chown $APP_USER:$APP_USER $APP_DIR

# Copy project files
cp -r . $APP_DIR/
ok "Files copied to $APP_DIR"

# ─── 4. Python virtualenv ────────────────────────────────────
log "Creating Python virtual environment..."
cd $APP_DIR
python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q
ok "Python dependencies installed"

# ─── 5. Environment file ─────────────────────────────────────
log "Setting up environment..."
if [ ! -f "$APP_DIR/.env" ]; then
    cp .env.example .env
    # Generate random secrets
    JWT_SECRET=$(python3 -c "import secrets; print(secrets.token_hex(32))")
    AGENT_SECRET=$(python3 -c "import secrets; print(secrets.token_hex(16))")
    sed -i "s/your-super-secret-jwt-key-min-32-chars-change-this/$JWT_SECRET/g" .env
    sed -i "s/your-internal-agent-secret-change-this/$AGENT_SECRET/g" .env
    sed -i "s/ENVIRONMENT=development/ENVIRONMENT=production/g" .env
    warn ".env created with generated secrets. Review and update ADMIN_PASSWORD!"
else
    ok ".env already exists, skipping"
fi

# ─── 6. Systemd services ─────────────────────────────────────
log "Installing systemd services..."

SERVICES=(
    "auth:8000:auth-service/main.py:auth_service.main:app"
    "planner:8001:agents/planner/main.py:agents.planner.main:app"
    "research:8002:agents/research/main.py:agents.research.main:app"
    "code:8003:agents/code/main.py:agents.code.main:app"
    "data:8004:agents/data/main.py:agents.data.main:app"
    "execution:8005:agents/execution/main.py:agents.execution.main:app"
    "orchestrator:8010:orchestrator/main.py:orchestrator.main:app"
)

for entry in "${SERVICES[@]}"; do
    IFS=':' read -r name port filepath module appvar <<< "$entry"
    SERVICE_FILE="/etc/systemd/system/agent-${name}.service"

    sudo tee "$SERVICE_FILE" > /dev/null << EOF
[Unit]
Description=AgentOS - ${name^} Service
After=network.target ollama.service
Wants=ollama.service

[Service]
Type=simple
User=$APP_USER
Group=$APP_USER
WorkingDirectory=$APP_DIR
EnvironmentFile=$APP_DIR/.env
ExecStart=$APP_DIR/venv/bin/python -m uvicorn ${module}:${appvar} --host 0.0.0.0 --port ${port} --workers 1
Restart=on-failure
RestartSec=5s
StandardOutput=journal
StandardError=journal
SyslogIdentifier=agent-${name}
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
EOF
    ok "Created service: agent-${name} (port ${port})"
done

sudo systemctl daemon-reload

# Enable and start all services
for entry in "${SERVICES[@]}"; do
    name=$(echo "$entry" | cut -d: -f1)
    sudo systemctl enable "agent-${name}"
    sudo systemctl start "agent-${name}" || warn "agent-${name} failed to start, check: journalctl -u agent-${name}"
done
ok "All services started"

# ─── 7. Build frontend ───────────────────────────────────────
log "Building React frontend..."
cd $APP_DIR/frontend

# Set production API URLs
EC2_PUBLIC_IP=$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4 2>/dev/null || echo "localhost")
cat > .env.production << EOF
VITE_API_URL=http://${EC2_PUBLIC_IP}
VITE_ORCHESTRATOR_URL=http://${EC2_PUBLIC_IP}/orchestrator
VITE_AGENT_BASE_URL=http://${EC2_PUBLIC_IP}
EOF

npm install --legacy-peer-deps -q
npm run build -q
ok "Frontend built"

# ─── 8. Nginx ────────────────────────────────────────────────
log "Configuring Nginx..."

# Deploy built frontend
sudo mkdir -p /var/www/multi-agent-platform
sudo cp -r $APP_DIR/frontend/dist/* /var/www/multi-agent-platform/
sudo chown -R www-data:www-data /var/www/multi-agent-platform

# Install Nginx config
sudo cp $APP_DIR/nginx/nginx.conf /etc/nginx/sites-available/multi-agent-platform
sudo sed -i "s/server_name _;/server_name ${EC2_PUBLIC_IP};/" /etc/nginx/sites-available/multi-agent-platform
sudo ln -sf /etc/nginx/sites-available/multi-agent-platform /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default

# Test and restart nginx
sudo nginx -t && sudo systemctl restart nginx
sudo systemctl enable nginx
ok "Nginx configured and restarted"

# ─── 9. Wait and health check ────────────────────────────────
log "Waiting for services to start..."
sleep 10

log "Running health checks..."
FAILED=0
for port in 8000 8001 8002 8003 8004 8005 8010; do
    if curl -sf "http://localhost:${port}/health" > /dev/null 2>&1; then
        ok "Port ${port} — healthy"
    else
        warn "Port ${port} — not responding yet (may still be starting)"
        FAILED=$((FAILED+1))
    fi
done

# ─── 10. Summary ─────────────────────────────────────────────
echo ""
echo -e "${GREEN}============================================================${NC}"
echo -e "${GREEN}  Deployment Complete!${NC}"
echo -e "${GREEN}============================================================${NC}"
echo ""
echo "  Platform URL:   http://${EC2_PUBLIC_IP}"
echo "  Auth Service:   http://${EC2_PUBLIC_IP}/auth/health"
echo "  Orchestrator:   http://${EC2_PUBLIC_IP}/orchestrator/health"
echo "  Marketplace:    http://${EC2_PUBLIC_IP}/marketplace"
echo ""
echo "  Default login:  admin / Admin@1234!"
echo ""
echo "  Logs:"
echo "    journalctl -u agent-orchestrator -f"
echo "    journalctl -u agent-research -f"
echo ""
echo "  Check all services:"
echo "    sudo systemctl status 'agent-*'"
echo ""
if [ $FAILED -gt 0 ]; then
    warn "$FAILED service(s) not yet healthy. Check logs above."
else
    ok "All services healthy!"
fi
