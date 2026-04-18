# AgentOS — Multi-Agent AI Platform

A production-ready multi-agent AI system with 5 specialized agents, an orchestrator, A2A communication protocol, JWT authentication, and a React marketplace UI. Uses **Ollama** for local LLM inference (no OpenAI API required).

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Nginx (Port 80/443)                   │
│         Rate limiting · HTTPS · Reverse proxy            │
└──────────┬───────────┬──────────────┬───────────────────┘
           │           │              │
    ┌──────▼──────┐   ┌▼──────────┐  ┌▼──────────────────┐
    │ Auth Service│   │  React UI │  │   Orchestrator     │
    │  Port 8000  │   │ Port 3000 │  │   Port 8010        │
    └─────────────┘   └───────────┘  └──────┬─────────────┘
                                             │ A2A Protocol
         ┌───────────────────────────────────┤
         │           │           │           │           │
    ┌────▼────┐ ┌────▼────┐ ┌───▼────┐ ┌───▼────┐ ┌────▼─────┐
    │ Planner │ │Research │ │  Code  │ │  Data  │ │Execution │
    │  :8001  │ │  :8002  │ │  :8003 │ │  :8004 │ │  :8005   │
    └────┬────┘ └────┬────┘ └───┬────┘ └───┬────┘ └────┬─────┘
         └───────────┴──────────┴───────────┴───────────┘
                              │
                    ┌─────────▼──────────┐
                    │   Ollama (LLM)     │
                    │ LLaMA 3.2 / Mistral│
                    │   Port 11434       │
                    └────────────────────┘
```

## 🔑 API Key Authentication

Users can now authenticate with API keys to access agents locally!

### How It Works

```
User → Login (Bearer Token) → Buy Agent (API Key) → Use Agent (X-API-Key)
```

**Quick Start:**
```bash
# 1. Run the setup script (or follow docs/API_KEY_GUIDE.md)
bash scripts/setup-api-key.sh

# 2. Use your API key
curl -X POST http://localhost:8003/run \
  -H "X-API-Key: sk-your-api-key-here..." \
  -H "Content-Type: application/json" \
  -d '{"task": "Generate Python code to fetch JSON"}'

# 3. Response includes skill card + tool metadata
{
  "success": true,
  "result": {...},
  "skill_card": {
    "name": "Code Agent",
    "tools": ["code_generate", "code_debug", ...],
    "capabilities": ["code generation", "debugging", ...]
  }
}
```

See [docs/API_KEY_GUIDE.md](docs/API_KEY_GUIDE.md) for complete guide.

---

All agents have **skill cards** and **MCP support**! This means:

- ✅ **Skill Cards**: Each agent exposes a `/card` endpoint with metadata about capabilities, tools, and parameters
- ✅ **MCP Integration**: All agents can be used as native tools in Claude, ChatGPT, and other AI systems
- ✅ **Unified MCP Server**: Single endpoint to access all agents as tools
- ✅ **Tool Discovery**: AI systems can automatically discover and use agent capabilities

**Quick Example:**
```bash
# Get agent metadata (skill card)
curl http://localhost:8001/card  # Planner agent

# Start MCP server for Claude integration
bash scripts/start-mcp.sh
```

See [docs/MCP_SKILL_CARDS.md](docs/MCP_SKILL_CARDS.md) for complete setup.

---

## 🎯 Agent Capabilities

Each agent is a specialized expert available as a **skill card** and MCP tool:

| Agent | Port | Purpose | Tools | Skill Card |
|-------|------|---------|-------|-----------|
| **Planner** | 8001 | Decompose complex tasks into subtasks | task_decomposition, agent_routing, dependency_mapping | ✅ `/card` |
| **Research** | 8002 | Retrieve and synthesize information | web_search, summarize, fact_check, compare, timeline | ✅ `/card` |
| **Code** | 8003 | Generate, debug, and review code | generate, debug, explain, refactor, review, test | ✅ `/card` |
| **Data** | 8004 | Analyze data and generate insights | data_analyze, sql_generate, ml_recommend, visualize | ✅ `/card` |
| **Execution** | 8005 | Execute tools and manage workflows | shell_execute, file_read, file_write, http_request | ✅ `/card` |
| **Orchestrator** | 8010 | Coordinate agents for complex tasks | (routes to all agents) | ✅ `/card` |

**Access Skill Cards:**
```bash
curl http://localhost:8001/card  # Planner
curl http://localhost:8002/card  # Research
curl http://localhost:8003/card  # Code
curl http://localhost:8004/card  # Data
curl http://localhost:8005/card  # Execution
curl http://localhost:8010/card  # Orchestrator
```

---

## 📁 Project Structure

```
multi-agent-platform/
├── mcp_server.py             # Unified MCP server for all agents
├── agents/
│   ├── planner/
│   │   ├── main.py           # Task decomposition agent [with skill card]
│   │   └── mcp_server.py     # MCP server for this agent
│   ├── research/
│   │   ├── main.py           # Information retrieval agent [with skill card]
│   │   └── mcp_server.py     # MCP server for this agent
│   ├── code/
│   │   ├── main.py           # Code generation/debug agent [with skill card]
│   │   └── mcp_server.py     # MCP server for this agent
│   ├── data/
│   │   ├── main.py           # Data analysis agent [with skill card]
│   │   └── mcp_server.py     # MCP server for this agent
│   └── execution/
│       ├── main.py           # Tool execution agent [with skill card]
│       └── mcp_server.py     # MCP server for this agent
├── orchestrator/
│   └── main.py               # Central coordination brain
├── auth-service/
│   ├── main.py               # JWT auth endpoints
│   └── jwt_handler.py        # Token generation/validation
├── common/
│   ├── models.py             # Shared Pydantic models
│   ├── mcp.py                # MCP helper utilities
│   ├── llm.py                # Ollama LLM abstraction
│   ├── a2a.py                # Agent-to-Agent communication
│   └── middleware.py         # Auth, rate limiting, logging
├── frontend/                 # React marketplace UI
│   └── src/
│       ├── pages/            # Dashboard, Marketplace, Orchestrator
│       ├── components/       # Layout, nav
│       ├── context/          # Auth context
│       └── utils/            # API client
├── nginx/nginx.conf          # Nginx reverse proxy config
├── configs/                  # Systemd service templates
├── scripts/
│   ├── deploy.sh             # EC2 one-click deployment
│   ├── start-local.sh        # Local development
│   ├── start-mcp.sh          # Start MCP servers (Linux/Mac)
│   └── start-mcp.bat         # Start MCP servers (Windows)
├── docs/
│   ├── MCP_SKILL_CARDS.md    # Skill cards & MCP setup guide
│   └── sample-requests.sh    # Example API calls
├── requirements.txt
└── .env.example
```

---

## 🚀 Quick Start (Local)

### Prerequisites
- Python 3.11+
- Node.js 18+
- [Ollama](https://ollama.ai) installed and running

### 1. Clone & setup
```bash
git clone <your-repo>
cd multi-agent-platform
cp .env.example .env        # Edit secrets!
```

### 2. Install & start Ollama
```bash
ollama serve &
ollama pull llama3.2
```

### 3. Start all services
```bash
bash scripts/start-local.sh
```

Or manually:
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Terminal 1-7 (each in separate terminal):
PYTHONPATH=. uvicorn auth_service.main:app --port 8000 --reload
PYTHONPATH=. uvicorn agents.planner.main:app --port 8001 --reload
PYTHONPATH=. uvicorn agents.research.main:app --port 8002 --reload
PYTHONPATH=. uvicorn agents.code.main:app --port 8003 --reload
PYTHONPATH=. uvicorn agents.data.main:app --port 8004 --reload
PYTHONPATH=. uvicorn agents.execution.main:app --port 8005 --reload
PYTHONPATH=. uvicorn orchestrator.main:app --port 8010 --reload

# Terminal 8 - Start MCP server (for Claude integration):
python mcp_server.py

# Terminal 9 - Frontend
cd frontend && npm install && npm run dev
```

### 4. Open in browser
- **Frontend**: http://localhost:3000 (admin / Admin@1234!)
- **Orchestrator API docs**: http://localhost:8010/docs
- **Auth API docs**: http://localhost:8000/docs

---

## ☁️ AWS EC2 Deployment

### Instance Requirements
| Spec | Minimum | Recommended |
|------|---------|-------------|
| Type | t3.medium | t3.large / g4dn.xlarge |
| RAM | 4 GB | 8 GB+ |
| Storage | 30 GB | 50 GB+ |
| OS | Ubuntu 22.04 LTS | Ubuntu 22.04 LTS |
| GPU | No | Yes (for faster LLM) |

### Security Group Rules
```
Inbound:
  - Port 22   (SSH) from your IP
  - Port 80   (HTTP) from 0.0.0.0/0
  - Port 443  (HTTPS) from 0.0.0.0/0 (after SSL setup)
```

### One-click deploy
```bash
# SSH into your EC2
ssh -i your-key.pem ubuntu@<EC2-PUBLIC-IP>

# Upload project
scp -r ./multi-agent-platform ubuntu@<EC2-PUBLIC-IP>:~/
ssh ubuntu@<EC2-PUBLIC-IP>

# Run deployment
cd multi-agent-platform
chmod +x scripts/deploy.sh
bash scripts/deploy.sh
```

### Manual EC2 steps
```bash
# Install dependencies
sudo apt-get update && sudo apt-get install -y \
    python3.11 python3.11-venv nginx nodejs npm

# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh
sudo systemctl enable ollama && sudo systemctl start ollama
ollama pull llama3.2

# App setup
sudo mkdir -p /opt/multi-agent-platform
sudo chown ubuntu:ubuntu /opt/multi-agent-platform
cp -r . /opt/multi-agent-platform/
cd /opt/multi-agent-platform

python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env with your secrets!

# Install systemd services (repeat for each agent)
sudo cp configs/orchestrator.service /etc/systemd/system/agent-orchestrator.service
sudo systemctl daemon-reload
sudo systemctl enable agent-orchestrator
sudo systemctl start agent-orchestrator

# Build & deploy frontend
cd frontend
npm install && npm run build
sudo mkdir -p /var/www/multi-agent-platform
sudo cp -r dist/* /var/www/multi-agent-platform/

# Configure Nginx
sudo cp nginx/nginx.conf /etc/nginx/sites-available/multi-agent-platform
sudo ln -s /etc/nginx/sites-available/multi-agent-platform /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl restart nginx
```

### HTTPS with Let's Encrypt
```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com
# Uncomment HTTPS section in nginx.conf
```

---

## 🔐 Authentication

### Endpoints
```
POST /auth/login      → { access_token, role, username }
POST /auth/refresh    → Rotate refresh token (HttpOnly cookie)
POST /auth/logout     → Invalidate refresh token
POST /auth/register   → Create new user
GET  /auth/users      → List users (admin only)
```

### Default Credentials
| Username | Password     | Role  |
|----------|-------------|-------|
| admin    | Admin@1234! | admin |
| user1    | User@1234!  | user  |

### Token Flow
```
1. POST /auth/login → access_token (30min) + refresh_token (HttpOnly cookie, 7d)
2. Use: Authorization: Bearer <access_token>
3. POST /auth/refresh → new access_token (old refresh token invalidated)
```

---

## 🤖 Agent API Reference

### Standard Request Format
```json
POST /run
Authorization: Bearer <token>
{
  "task": "What you want the agent to do",
  "context": { "key": "optional context" },
  "session_id": "optional-session-id"
}
```

### Standard Response Format
```json
{
  "success": true,
  "agent_name": "research",
  "task": "original task",
  "result": { ... },
  "metadata": { ... },
  "duration_ms": 1234.5,
  "timestamp": 1234567890.0
}
```

### Orchestrator Request
```json
POST /orchestrator/run
{
  "query": "Your complex multi-agent query",
  "context": {},
  "parallel": false
}
```

### A2A Message Format
```json
{
  "message_id": "uuid",
  "from_agent": "orchestrator",
  "to_agent": "research",
  "task": "Research transformer architecture",
  "context": { ... },
  "timestamp": 1234567890.0,
  "retry_count": 0
}
```

---

## 🛠 Adding a New Agent

1. Create `agents/my_agent/main.py` using existing agents as template
2. Add to `AGENT_REGISTRY` in `common/a2a.py`
3. Add env var `MY_AGENT_URL=http://localhost:800X` in `.env`
4. Update `orchestrator/main.py` agent_urls dict
5. Create systemd service in `configs/`
6. Add to `AGENT_META` in `frontend/src/pages/AgentDetailPage.jsx`

---

## 📊 Monitoring & Logs

```bash
# View specific service logs
journalctl -u agent-orchestrator -f
journalctl -u agent-research -f

# View all agent logs
journalctl -u 'agent-*' -f

# Health checks
curl http://localhost:8010/agents/status
curl http://localhost:8001/health
curl http://localhost:8002/health

# Nginx logs
tail -f /var/log/nginx/multi-agent-access.log
```

---

## 🔧 Configuration Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `JWT_SECRET_KEY` | (required) | JWT signing secret (min 32 chars) |
| `OLLAMA_MODEL` | `llama3.2` | LLM model name |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `LLM_TIMEOUT` | `120` | LLM request timeout (seconds) |
| `RATE_LIMIT_REQUESTS` | `60` | Requests per window |
| `RATE_LIMIT_WINDOW` | `60` | Rate limit window (seconds) |
| `SAFE_EXECUTION` | `true` | Block dangerous shell commands |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token lifetime |

---

## ⚠️ Production Checklist

- [ ] Change all secrets in `.env`
- [ ] Set `ENVIRONMENT=production`
- [ ] Configure HTTPS (Let's Encrypt)
- [ ] Change default admin password
- [ ] Review `SAFE_EXECUTION` settings
- [ ] Set up log rotation
- [ ] Configure backups for user data
- [ ] Replace in-memory user store with PostgreSQL
- [ ] Replace in-memory rate limiter with Redis
- [ ] Set up monitoring (Prometheus/Grafana)
- [ ] Review Nginx rate limits

---

## 📄 License

MIT License - see LICENSE file for details.
