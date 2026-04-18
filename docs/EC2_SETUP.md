# ============================================================
# EC2 Manual Setup Reference
# Step-by-step commands for Ubuntu 22.04 LTS
# ============================================================

# ── 0. Launch EC2 Instance ───────────────────────────────────
# Recommended specs:
#   AMI: Ubuntu Server 22.04 LTS (64-bit)
#   Instance type: t3.large (8GB RAM) or t3.medium (4GB min)
#   Storage: 30 GB gp3
#   Security Group:
#     - SSH (22) from your IP
#     - HTTP (80) from 0.0.0.0/0
#     - HTTPS (443) from 0.0.0.0/0
#
# After launch, SSH in:
#   ssh -i your-key.pem ubuntu@<EC2-PUBLIC-IP>

# ── 1. System Update ─────────────────────────────────────────
sudo apt-get update && sudo apt-get upgrade -y
sudo apt-get install -y \
    python3.11 \
    python3.11-venv \
    python3-pip \
    nginx \
    curl \
    git \
    nodejs \
    npm \
    jq \
    htop \
    build-essential

# ── 2. Install Ollama ────────────────────────────────────────
curl -fsSL https://ollama.ai/install.sh | sh
sudo systemctl enable ollama
sudo systemctl start ollama

# Wait for Ollama to start
sleep 5

# Pull the LLaMA model (5-15 minutes on first run)
ollama pull llama3.2

# Verify model is loaded
ollama list

# ── 3. Upload project files ──────────────────────────────────
# From your LOCAL machine:
#   scp -r ./multi-agent-platform ubuntu@<EC2-IP>:~/

# Or clone from git:
#   git clone https://github.com/your-repo/multi-agent-platform.git

# ── 4. Setup application ─────────────────────────────────────
cd ~/multi-agent-platform

# Create Python venv
python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Setup environment
cp .env.example .env
nano .env  # Edit: JWT_SECRET_KEY, INTERNAL_AGENT_SECRET, ADMIN_PASSWORD

# Move app to /opt
sudo cp -r ~/multi-agent-platform /opt/
sudo chown -R ubuntu:ubuntu /opt/multi-agent-platform

# ── 5. Install systemd services ──────────────────────────────
cd /opt/multi-agent-platform

# Install all service files
sudo cp configs/auth.service        /etc/systemd/system/agent-auth.service
sudo cp configs/planner.service     /etc/systemd/system/agent-planner.service
sudo cp configs/research.service    /etc/systemd/system/agent-research.service
sudo cp configs/code.service        /etc/systemd/system/agent-code.service
sudo cp configs/data.service        /etc/systemd/system/agent-data.service
sudo cp configs/execution.service   /etc/systemd/system/agent-execution.service
sudo cp configs/orchestrator.service /etc/systemd/system/agent-orchestrator.service

# Reload systemd and enable all services
sudo systemctl daemon-reload

for svc in auth planner research code data execution orchestrator; do
    sudo systemctl enable  agent-$svc
    sudo systemctl start   agent-$svc
    echo "Started: agent-$svc"
done

# Check status
sudo systemctl status 'agent-*'

# View logs if any service fails
journalctl -u agent-orchestrator -n 50

# ── 6. Build frontend ────────────────────────────────────────
EC2_IP=$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4)

cd /opt/multi-agent-platform/frontend
cat > .env.production << EOF
VITE_API_URL=http://${EC2_IP}
VITE_ORCHESTRATOR_URL=http://${EC2_IP}/orchestrator
VITE_AGENT_BASE_URL=http://${EC2_IP}
EOF

npm install
npm run build

# Deploy built files
sudo mkdir -p /var/www/multi-agent-platform
sudo cp -r dist/* /var/www/multi-agent-platform/
sudo chown -R www-data:www-data /var/www/multi-agent-platform

# ── 7. Configure Nginx ───────────────────────────────────────
sudo cp /opt/multi-agent-platform/nginx/nginx.conf \
    /etc/nginx/sites-available/multi-agent-platform

# Update server_name with EC2 public IP
sudo sed -i "s/server_name _;/server_name ${EC2_IP};/" \
    /etc/nginx/sites-available/multi-agent-platform

# Enable site
sudo ln -sf /etc/nginx/sites-available/multi-agent-platform \
    /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default

# Test & restart
sudo nginx -t
sudo systemctl restart nginx
sudo systemctl enable nginx

# ── 8. Verify deployment ─────────────────────────────────────
echo "=== Service Status ==="
for port in 8000 8001 8002 8003 8004 8005 8010; do
    status=$(curl -sf -o /dev/null -w "%{http_code}" http://localhost:$port/health)
    echo "Port $port: HTTP $status"
done

echo ""
echo "=== Platform Access ==="
echo "Frontend:     http://${EC2_IP}"
echo "Auth API:     http://${EC2_IP}/auth/login"
echo "Orchestrator: http://${EC2_IP}/orchestrator/health"
echo "Login:        admin / (your ADMIN_PASSWORD from .env)"

# ── 9. Optional: HTTPS with Let's Encrypt ────────────────────
# Requires a domain name pointing to your EC2 public IP
#
# sudo apt install certbot python3-certbot-nginx
# sudo certbot --nginx -d yourdomain.com
#
# Then uncomment the HTTPS block in nginx/nginx.conf

# ── 10. Useful management commands ──────────────────────────
#
# Check all services:
#   sudo systemctl status 'agent-*'
#
# Restart a service:
#   sudo systemctl restart agent-orchestrator
#
# View live logs:
#   journalctl -u agent-orchestrator -f
#   journalctl -u 'agent-*' -f
#
# Restart Ollama:
#   sudo systemctl restart ollama
#
# Update deployed code:
#   cd /opt/multi-agent-platform
#   git pull  # or re-copy files
#   sudo systemctl restart 'agent-*'
#
# Check disk usage:
#   df -h
#   du -sh /root/.ollama/  # LLM models storage
