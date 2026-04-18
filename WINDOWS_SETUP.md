# Windows Setup Guide - AgentOS Multi-Agent Platform

## Quick Start (Windows)

### Option 1: PowerShell (Recommended)
```powershell
# From project root
powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1
```

### Option 2: Command Prompt
```cmd
# From project root
cmd /c scripts\setup.bat
cmd /c scripts\start-local.bat
```

---

## Prerequisites

### 1. Install Python (3.10+)
- Download from: https://www.python.org/downloads/
- **Important**: Check "Add Python to PATH" during installation
- Verify: `python --version`

### 2. Install Node.js (18+)
- Download from: https://nodejs.org/
- Verify: `node --version` and `npm --version`

### 3. Choose an LLM Provider

#### Option A: Ollama (Local, Free)
- Download: https://ollama.ai
- Install and run Ollama
- Default model will be pulled automatically
- Set in `.env`: `LLM_PROVIDER=ollama`

#### Option B: Groq (Cloud, Free Tier)
- Sign up: https://console.groq.com/keys
- Create API key
- Free tier includes:
  - mixtral-8x7b-32768 (fast, versatile)
  - llama-3-70b-8192 (most capable)
  - llama-3-8b-8192 (smallest/fastest)
- Set in `.env`:
  ```
  LLM_PROVIDER=groq
  GROQ_API_KEY=your_key_here
  GROQ_MODEL=mixtral-8x7b-32768
  ```

#### Option C: OpenAI (Paid)
- Get API key: https://platform.openai.com/account/api-keys
- Set in `.env`:
  ```
  LLM_PROVIDER=openai
  OPENAI_API_KEY=your_key_here
  OPENAI_MODEL=gpt-3.5-turbo
  ```

#### Option D: Anthropic (Paid)
- Get API key: https://console.anthropic.com/
- Set in `.env`:
  ```
  LLM_PROVIDER=anthropic
  ANTHROPIC_API_KEY=your_key_here
  ANTHROPIC_MODEL=claude-3-haiku-20240307
  ```

---

## Step-by-Step Setup

### 1. Run Setup Script
```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
```

This will:
- ✓ Check Python and Node.js installation
- ✓ Create virtualenv
- ✓ Install Python dependencies
- ✓ Create `.env` file from template
- ✓ Install npm packages

### 2. Configure Environment (`.env`)

Edit the `.env` file (created in project root):

**Required:**
```
JWT_SECRET_KEY=your_secret_key_here
ADMIN_PASSWORD=YourSecurePassword123!
LLM_PROVIDER=groq  # or ollama, openai, anthropic
```

**For Groq:**
```
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=mixtral-8x7b-32768
```

**For Ollama:**
```
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:1.5b
```

### 3. Start Services

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1
```

Or with Command Prompt:
```cmd
cmd /c scripts\start-local.bat
```

Wait for initialization (6 seconds). You'll see:
```
============================================================
  AgentOS Multi-Agent Platform — Running
============================================================

  Frontend:       http://localhost:3000
  Auth Service:   http://localhost:8000/docs
  Planner:        http://localhost:8001/docs
  Research:       http://localhost:8002/docs
  Code:           http://localhost:8003/docs
  Data:           http://localhost:8004/docs
  Execution:      http://localhost:8005/docs
  Orchestrator:   http://localhost:8010/docs

  Default login:  admin / Admin@1234!
  Logs dir:       {TEMP}\agent-logs\
```

### 4. Access the Platform

- **Frontend**: http://localhost:3000
  - Default login: `admin` / `Admin@1234!`
  - Agent marketplace with skill cards
  - Orchestrator for multi-agent queries

- **API Docs**: http://localhost:8000/docs (Auth Service)
  - Interactive API documentation for each service
  - Test endpoints directly

---

## Service Overview

| Service | Port | Description |
|---------|------|-------------|
| Frontend | 3000 | React UI with marketplace and orchestrator |
| Auth | 8000 | JWT authentication, user management |
| Planner | 8001 | Task decomposition and planning |
| Research | 8002 | Information gathering and research |
| Code | 8003 | Code generation and analysis |
| Data | 8004 | Data processing and analysis |
| Execution | 8005 | Code execution (sandboxed) |
| Orchestrator | 8010 | Central coordination, multi-agent orchestration |

---

## Advanced Configuration

### Rate Limiting
```env
RATE_LIMIT_REQUESTS=60
RATE_LIMIT_WINDOW=60
```

### CORS (for API access from other domains)
```env
CORS_ORIGINS=http://localhost:3000,http://your-domain.com
```

### Logging
```env
LOG_LEVEL=DEBUG  # or INFO, WARNING, ERROR
ENVIRONMENT=development
```

### Agent Timeouts
```env
AGENT_TIMEOUT=60  # seconds
LLM_TIMEOUT=120   # seconds
```

---

## Troubleshooting

### "make: The term 'make' is not recognized"
Windows doesn't have `make` by default. Use the scripts in `scripts/` folder:
- `setup.ps1` or `setup.bat` for setup
- `start-local.ps1` or `start-local.bat` for running

### "Python not found"
- Make sure Python is installed: https://www.python.org/
- Check "Add Python to PATH" during installation
- Restart your terminal after installing Python

### "Node.js not found"
- Install Node.js from https://nodejs.org/
- Restart your terminal after installing
- Verify: `node --version`

### "API Key not working"
- Check `.env` file for typos
- Make sure key is set correctly without quotes
- Verify key is active on provider's dashboard
- For Groq: https://console.groq.com/keys
- For OpenAI: https://platform.openai.com/account/api-keys

### Services won't start
- Check logs in: `%TEMP%\agent-logs\`
- Common issues:
  - Port already in use: Change port numbers in `.env`
  - Python/npm not installed: See prerequisites
  - Virtual environment not activated: Run setup script again

### "Connection refused" errors
- Make sure all services are started
- Check if services are still running
- Review logs: `%TEMP%\agent-logs\orchestrator.log`

### Frontend shows blank or errors
- Check browser console for errors
- Verify API URLs in `frontend/.env`:
  ```
  VITE_API_URL=http://localhost:8000
  VITE_ORCHESTRATOR_URL=http://localhost:8010
  ```
- Check if auth service is running: http://localhost:8000/health

---

## API Usage Examples

### 1. Login and Get JWT Token
```powershell
$response = Invoke-WebRequest -Uri "http://localhost:8000/login" `
  -Method POST `
  -Body @{username="admin"; password="Admin@1234!"} `
  -ContentType "application/x-www-form-urlencoded"
$token = ($response.Content | ConvertFrom-Json).access_token
```

### 2. Access Orchestrator (requires JWT)
```powershell
$headers = @{Authorization = "Bearer $token"}
$query = @{query="What is the capital of France?"} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8010/orchestrator" `
  -Method POST `
  -Headers $headers `
  -Body $query `
  -ContentType "application/json"
```

### 3. Browse Agent Marketplace
```powershell
Invoke-WebRequest -Uri "http://localhost:8000/agents/discover" `
  -Headers $headers | ConvertFrom-Json | ConvertTo-Json
```

---

## Public Agent Access (via URL)

Share agents with public users:

1. **Generate public token**:
   ```
   POST /public/tokens
   {
     "agent_name": "Orchestrator",
     "expiry_hours": 24
   }
   ```

2. **Share URL with public user**:
   ```
   https://your-domain.com/agent/orchestrator?token=PUBLIC_TOKEN_HERE
   ```

3. **Frontend automatically verifies token** before allowing access

---

## MCP (Model Context Protocol) Integration

Currently not included but can be added. MCP allows:
- Integration with Claude, ChatGPT, other AI tools
- Agent capabilities as "tools" in external AI systems
- Two-way communication between agents and AI clients

To add MCP support:
1. Install: `pip install mcp`
2. Create MCP server wrapper for orchestrator
3. Expose agent endpoints as MCP tools
4. Configure in external AI platform

---

## Next Steps

1. **Explore agents in frontend** (http://localhost:3000)
2. **Test with Orchestrator** - ask it complex multi-step questions
3. **Check API docs** (http://localhost:8000/docs)
4. **Review agent logs** (`.env` -> `LOG_LEVEL=DEBUG`)
5. **Customize agents** - modify agent behavior in `agents/*/main.py`

---

## Production Deployment

For EC2 or other cloud platforms:
1. See [EC2_SETUP.md](docs/EC2_SETUP.md)
2. Use Docker: `docker-compose up -d`
3. Configure nginx reverse proxy
4. Set appropriate JWT secrets
5. Use real database instead of in-memory user store
6. Configure proper CORS origins

---

## Support & Documentation

- **API Docs**: http://localhost:8000/docs (Swagger UI)
- **Postman Collection**: `docs/AgentOS.postman_collection.json`
- **Sample Requests**: `docs/sample-requests.sh`
- **Security Audit**: `python scripts/security_check.py`
- **Integration Tests**: `python scripts/test_integration.py`
