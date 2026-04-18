#!/bin/bash
# ============================================================
# Local Development Start Script
# Starts all services with hot-reload
# Run from project root: bash scripts/start-local.sh
# ============================================================

set -euo pipefail
BLUE='\033[0;34m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
log() { echo -e "${BLUE}[$(date '+%H:%M:%S')] $1${NC}"; }
ok()  { echo -e "${GREEN}✓ $1${NC}"; }
warn(){ echo -e "${YELLOW}⚠ $1${NC}"; }

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# Load env
if [ -f .env ]; then
    set -o allexport
    source .env
    set +o allexport
    ok ".env loaded"
else
    cp .env.example .env
    warn "Created .env from template — please edit secrets then rerun"
    exit 1
fi

# Check / create venv
if [ ! -d venv ]; then
    log "Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt -q
    ok "Dependencies installed"
else
    source venv/bin/activate
fi

# Check Ollama
if curl -sf http://localhost:11434/api/tags > /dev/null 2>&1; then
    ok "Ollama is running"
else
    log "Starting Ollama..."
    ollama serve > /tmp/ollama.log 2>&1 &
    sleep 4
    if curl -sf http://localhost:11434/api/tags > /dev/null 2>&1; then
        ok "Ollama started"
    else
        warn "Ollama not responding — agents will start in degraded mode"
    fi
fi

mkdir -p /tmp/agent-logs

# Service definitions: "name port module:app"
SERVICES=(
    "auth-service   8000 auth_service.main:app"
    "planner        8001 agents.planner.main:app"
    "research       8002 agents.research.main:app"
    "code           8003 agents.code.main:app"
    "data           8004 agents.data.main:app"
    "execution      8005 agents.execution.main:app"
    "orchestrator   8010 orchestrator.main:app"
)

PIDS=()

for svc in "${SERVICES[@]}"; do
    read -r name port module <<< "$svc"
    log "Starting $name on port $port..."
    PYTHONPATH="$ROOT" python -m uvicorn "$module" \
        --host 0.0.0.0 --port "$port" --reload \
        > "/tmp/agent-logs/${name}.log" 2>&1 &
    PIDS+=($!)
    ok "$name started (PID $!, log: /tmp/agent-logs/${name}.log)"
    sleep 0.3
done

# Start frontend
log "Starting React frontend..."
cd frontend
if [ ! -d node_modules ]; then
    npm install -q
fi
npm run dev > /tmp/agent-logs/frontend.log 2>&1 &
PIDS+=($!)
ok "Frontend started (log: /tmp/agent-logs/frontend.log)"
cd "$ROOT"

# Trap Ctrl+C to clean up all child processes
cleanup() {
    echo ""
    log "Shutting down all services..."
    for pid in "${PIDS[@]}"; do
        kill "$pid" 2>/dev/null || true
    done
    ok "All services stopped"
    exit 0
}
trap cleanup EXIT INT TERM

log "Waiting 6s for services to initialize..."
sleep 6

echo ""
echo -e "${GREEN}============================================================${NC}"
echo -e "${GREEN}  AgentOS Multi-Agent Platform — Running${NC}"
echo -e "${GREEN}============================================================${NC}"
echo ""
echo "  Frontend:       http://localhost:3000"
echo "  Auth Service:   http://localhost:8000/docs"
echo "  Planner:        http://localhost:8001/docs"
echo "  Research:       http://localhost:8002/docs"
echo "  Code:           http://localhost:8003/docs"
echo "  Data:           http://localhost:8004/docs"
echo "  Execution:      http://localhost:8005/docs"
echo "  Orchestrator:   http://localhost:8010/docs"
echo ""
echo "  Default login:  admin / Admin@1234!"
echo "  Logs dir:       /tmp/agent-logs/"
echo ""
echo "  Run tests:      python3 scripts/test_integration.py"
echo "  Security audit: python3 scripts/security_check.py"
echo ""
echo "  Press Ctrl+C to stop all services"
echo ""

# Keep alive — wait for any child to exit
wait
