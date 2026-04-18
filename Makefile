# ============================================================
# Makefile — Multi-Agent Platform Developer Commands
# ============================================================

.PHONY: help setup install dev stop test lint clean deploy docker-up docker-down

PYTHON := python3
VENV := venv
PIP := $(VENV)/bin/pip
UVICORN := $(VENV)/bin/uvicorn

# Default target
help:
	@echo ""
	@echo "  AgentOS — Multi-Agent Platform"
	@echo "  ================================"
	@echo ""
	@echo "  Setup:"
	@echo "    make setup        Create venv and install dependencies"
	@echo "    make install      Install Python requirements"
	@echo "    make env          Copy .env.example to .env"
	@echo ""
	@echo "  Development:"
	@echo "    make dev          Start all services (local dev)"
	@echo "    make stop         Stop all local services"
	@echo "    make frontend     Start frontend only"
	@echo ""
	@echo "  Testing:"
	@echo "    make test         Run API health checks"
	@echo "    make test-auth    Test auth endpoints"
	@echo ""
	@echo "  Docker:"
	@echo "    make docker-up    Start with Docker Compose"
	@echo "    make docker-down  Stop Docker services"
	@echo "    make docker-logs  Tail Docker logs"
	@echo ""
	@echo "  Deploy:"
	@echo "    make deploy       Run EC2 deployment script"
	@echo "    make nginx-test   Test nginx configuration"
	@echo ""
	@echo "  Cleanup:"
	@echo "    make clean        Remove build artifacts"
	@echo "    make clean-all    Remove venv and node_modules too"
	@echo ""

# ─── Setup ───────────────────────────────────────────────────
setup: install env
	@echo "✓ Setup complete. Edit .env then run: make dev"

install:
	@echo "Creating virtual environment..."
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip -q
	$(PIP) install -r requirements.txt -q
	@echo "✓ Python dependencies installed"

env:
	@if [ ! -f .env ]; then cp .env.example .env && echo "✓ .env created — please edit it!"; \
	else echo "✓ .env already exists"; fi

# ─── Development ─────────────────────────────────────────────
dev:
	@chmod +x scripts/start-local.sh
	@bash scripts/start-local.sh

stop:
	@pkill -f "uvicorn" 2>/dev/null || true
	@pkill -f "vite" 2>/dev/null || true
	@echo "✓ All services stopped"

frontend:
	@cd frontend && npm install -q && npm run dev

# ─── Services (individual) ───────────────────────────────────
auth:
	PYTHONPATH=. $(VENV)/bin/uvicorn auth_service.main:app --port 8000 --reload

planner:
	PYTHONPATH=. $(VENV)/bin/uvicorn agents.planner.main:app --port 8001 --reload

research:
	PYTHONPATH=. $(VENV)/bin/uvicorn agents.research.main:app --port 8002 --reload

code:
	PYTHONPATH=. $(VENV)/bin/uvicorn agents.code.main:app --port 8003 --reload

data:
	PYTHONPATH=. $(VENV)/bin/uvicorn agents.data.main:app --port 8004 --reload

execution:
	PYTHONPATH=. $(VENV)/bin/uvicorn agents.execution.main:app --port 8005 --reload

orchestrator:
	PYTHONPATH=. $(VENV)/bin/uvicorn orchestrator.main:app --port 8010 --reload

# ─── Testing ─────────────────────────────────────────────────
test:
	@echo "Running health checks..."
	@for port in 8000 8001 8002 8003 8004 8005 8010; do \
		status=$$(curl -sf -o /dev/null -w "%{http_code}" http://localhost:$$port/health 2>/dev/null || echo "000"); \
		if [ "$$status" = "200" ]; then \
			echo "  ✓ Port $$port — OK"; \
		else \
			echo "  ✗ Port $$port — FAILED (HTTP $$status)"; \
		fi; \
	done

test-auth:
	@echo "Testing auth service..."
	@TOKEN=$$(curl -sf -X POST http://localhost:8000/auth/login \
		-H "Content-Type: application/json" \
		-d '{"username":"admin","password":"Admin@1234!"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])") && \
	echo "  ✓ Login successful, token: $${TOKEN:0:30}..." && \
	echo "  ✓ Auth working correctly"

test-orchestrator:
	@echo "Testing orchestrator..."
	@TOKEN=$$(curl -sf -X POST http://localhost:8000/auth/login \
		-H "Content-Type: application/json" \
		-d '{"username":"admin","password":"Admin@1234!"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])") && \
	curl -sf -X POST http://localhost:8010/run \
		-H "Content-Type: application/json" \
		-H "Authorization: Bearer $$TOKEN" \
		-d '{"query": "What is 2+2?", "parallel": false}' | python3 -m json.tool

# ─── Docker ──────────────────────────────────────────────────
docker-up:
	docker-compose up -d
	@echo "✓ Services starting... (check with: make docker-logs)"

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f --tail=100

docker-build:
	docker-compose build --no-cache

# ─── Deploy ──────────────────────────────────────────────────
deploy:
	@chmod +x scripts/deploy.sh
	@bash scripts/deploy.sh

nginx-test:
	@sudo nginx -t && echo "✓ Nginx config valid"

nginx-reload:
	@sudo systemctl reload nginx && echo "✓ Nginx reloaded"

# ─── Ollama ──────────────────────────────────────────────────
ollama-start:
	@ollama serve &>/tmp/ollama.log & echo "✓ Ollama started"

ollama-pull:
	@ollama pull llama3.2

ollama-list:
	@ollama list

# ─── Cleanup ─────────────────────────────────────────────────
clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	rm -rf frontend/dist/ 2>/dev/null || true
	@echo "✓ Build artifacts cleaned"

clean-all: clean
	rm -rf $(VENV) frontend/node_modules
	@echo "✓ Full clean complete"

# ─── Logs ────────────────────────────────────────────────────
logs-auth:
	journalctl -u agent-auth -f

logs-orch:
	journalctl -u agent-orchestrator -f

logs-all:
	journalctl -u 'agent-*' -f
