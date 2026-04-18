# QuickStart - Windows Users

This guide gets you up and running on Windows in 5 minutes.

---

## TL;DR

```powershell
# Run these commands from project root
powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1
```

Then open: **http://localhost:3000**

---

## Prerequisites (1 minute)

### Download & Install
1. **Python 3.10+** - https://www.python.org/downloads/
   - ✓ Check "Add Python to PATH"
2. **Node.js 18+** - https://nodejs.org/
3. **Choose ONE LLM provider**:
   - **Ollama** (local, free): https://ollama.ai
   - **Groq** (cloud, free): https://console.groq.com/keys ← Recommended
   - **OpenAI** (paid): https://platform.openai.com/
   - **Anthropic** (paid): https://console.anthropic.com/

### Verify Installation
```powershell
python --version    # Should be 3.10+
node --version      # Should be 18+
npm --version
```

---

## Setup (2 minutes)

### Option 1: PowerShell (Recommended)
```powershell
cd D:\multi-agent-platform\multi-agent-platform
powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
```

### Option 2: Command Prompt
```cmd
cd D:\multi-agent-platform\multi-agent-platform
cmd /c scripts\setup.bat
```

**What it does:**
- ✓ Creates Python virtualenv
- ✓ Installs dependencies
- ✓ Creates `.env` file
- ✓ Installs npm packages

---

## Configuration (1 minute)

### Edit `.env` file (created in project root)

**Minimal setup:**
```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_api_key_here
```

**Or use Ollama (local):**
```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
```

> **Get Groq API key**: https://console.groq.com/keys (free, no credit card needed)

---

## Start Platform (1 minute)

### Option 1: PowerShell (Recommended)
```powershell
powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1
```

### Option 2: Command Prompt
```cmd
cmd /c scripts\start-local.bat
```

**Wait for this message:**
```
============================================================
  AgentOS Multi-Agent Platform — Running
============================================================

  Frontend:       http://localhost:3000
  Auth Service:   http://localhost:8000/docs
  Orchestrator:   http://localhost:8010/docs
  
  Default login:  admin / Admin@1234!
```

---

## Access Platform

### Frontend UI
- **URL**: http://localhost:3000
- **Login**: `admin` / `Admin@1234!`
- **Features**:
  - Agent marketplace with skill cards
  - Orchestrator for multi-agent queries
  - Public agent access

### API Docs
- **Auth Service**: http://localhost:8000/docs
- **Orchestrator**: http://localhost:8010/docs
- **Try it out**: Direct API testing in Swagger UI

### Public Agent Discovery
```powershell
Invoke-WebRequest -Uri "http://localhost:8010/agents/discover" | Select-Object -ExpandProperty Content
```

---

## Quick Examples

### Query the Orchestrator (No Auth)
```powershell
$body = @{
    query = "What is the capital of France?"
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8010/agents/public/orchestrator" `
  -Method POST `
  -Body $body `
  -ContentType "application/json" | Select-Object -ExpandProperty Content
```

### Login and Get JWT Token
```powershell
$response = Invoke-WebRequest -Uri "http://localhost:8000/login" `
  -Method POST `
  -Body @{username="admin"; password="Admin@1234!"} `
  -ContentType "application/x-www-form-urlencoded"

$token = ($response.Content | ConvertFrom-Json).access_token
Write-Host "Token: $token"
```

### Use Token to Access Protected Endpoints
```powershell
$headers = @{Authorization = "Bearer $token"}

Invoke-WebRequest -Uri "http://localhost:8010/agents/status" `
  -Headers $headers | Select-Object -ExpandProperty Content
```

---

## Public Access (Share with Others)

### Generate Shareable Link
```powershell
Invoke-WebRequest -Uri "http://localhost:8010/agents/public/token?agent=orchestrator&hours=24" | Select-Object -ExpandProperty Content
```

Response:
```json
{
  "token": "eyJhbGci...",
  "public_url": "https://your-domain.com/agent/orchestrator?token=eyJhbGci...",
  "expires_in_hours": 24
}
```

Share the `public_url` with anyone - no login required!

---

## Troubleshooting

### "Python not found"
```powershell
# Reinstall Python from https://www.python.org/
# Make sure "Add Python to PATH" is checked
# Restart PowerShell after installing
```

### "Node.js not found"
```powershell
# Reinstall Node.js from https://nodejs.org/
# Restart PowerShell after installing
```

### Services won't start
```powershell
# Check logs
Get-Content "$env:TEMP\agent-logs\orchestrator.log"

# Common issues:
# - Port already in use: Change ports in .env
# - Virtual environment not activated: Run setup script again
# - Dependencies missing: Run: pip install -r requirements.txt
```

### "GROQ_API_KEY" errors
```powershell
# 1. Get key from https://console.groq.com/keys
# 2. Edit .env file
# 3. Set: GROQ_API_KEY=your_key_here_without_quotes
# 4. Restart services
```

### "Cannot find module 'mcp'"
```powershell
# Optional: MCP is not required for basic functionality
# But if you want it:
pip install mcp
```

---

## Services Overview

| Port | Service | URL |
|------|---------|-----|
| 3000 | Frontend | http://localhost:3000 |
| 8000 | Auth | http://localhost:8000/docs |
| 8001 | Planner | http://localhost:8001/docs |
| 8002 | Research | http://localhost:8002/docs |
| 8003 | Code | http://localhost:8003/docs |
| 8004 | Data | http://localhost:8004/docs |
| 8005 | Execution | http://localhost:8005/docs |
| 8010 | Orchestrator | http://localhost:8010/docs |

---

## LLM Provider Comparison

| Provider | Cost | Speed | Quality | Setup |
|----------|------|-------|---------|-------|
| **Ollama** | Free | Slow (local) | Good | Download binary |
| **Groq** | Free tier | Fast | Excellent | Get API key |
| **OpenAI** | Paid | Fast | Excellent | Get API key + credits |
| **Anthropic** | Paid | Fast | Excellent | Get API key + credits |

**Recommendation for beginners**: Groq (free, fast, easy)

---

## Advanced Features

### 1. Public API Access
See [docs/PUBLIC_API.md](docs/PUBLIC_API.md) for:
- Share agents via URLs
- Public token generation
- API examples in multiple languages
- MCP integration guide

### 2. MCP Integration (Optional)
Connect your agents to Claude, ChatGPT, and local LLMs:
```bash
pip install mcp
# See docs/MCP_INTEGRATION.md
```

### 3. Custom LLM Configuration
Edit `.env` to switch providers:
```env
# Current: Groq
LLM_PROVIDER=groq

# To try another:
LLM_PROVIDER=ollama
# OR
LLM_PROVIDER=openai
# OR
LLM_PROVIDER=anthropic
```

---

## Common Tasks

### Stop All Services
PowerShell: Press `Ctrl+C` once
- Services close gracefully in reverse order

### View Logs
```powershell
# Check latest logs
Get-ChildItem "$env:TEMP\agent-logs\" | Sort-Object LastWriteTime -Descending | Select-Object -First 1 | % { Get-Content $_.FullName -Tail 50 }

# Or open directly
notepad "$env:TEMP\agent-logs\orchestrator.log"
```

### Change Admin Password
Edit `.env`:
```env
ADMIN_PASSWORD=YourNewPassword123!
```
Restart services for it to take effect.

### Change JWT Secret
Edit `.env`:
```env
JWT_SECRET_KEY=your_long_random_string_here_min_32_chars
```
⚠️ All existing tokens will be invalid!

### Enable Debug Logging
Edit `.env`:
```env
LOG_LEVEL=DEBUG
```

---

## Production Notes

For deploying to cloud (AWS EC2, Azure, etc.):
1. See [docs/EC2_SETUP.md](docs/EC2_SETUP.md)
2. Use Docker: `docker-compose up -d`
3. Configure proper HTTPS/TLS
4. Update CORS_ORIGINS in .env
5. Use real database (not in-memory)
6. Rotate JWT secrets

---

## Getting Help

### Check Status
```powershell
# Health check all services
foreach ($port in @(8000, 8001, 8002, 8003, 8004, 8005, 8010)) {
    $health = Invoke-WebRequest -Uri "http://localhost:$port/health" -ErrorAction SilentlyContinue
    if ($health) {
        Write-Host "Port $port: ✓"
    } else {
        Write-Host "Port $port: ✗"
    }
}
```

### Run Tests
```powershell
python scripts/test_integration.py
```

### Security Audit
```powershell
python scripts/security_check.py
```

---

## Documentation

- **README**: Main project documentation
- **WINDOWS_SETUP.md**: Detailed Windows setup guide
- **docs/PUBLIC_API.md**: Public API examples & MCP integration
- **docs/MCP_INTEGRATION.md**: Full MCP setup guide
- **docs/EC2_SETUP.md**: Cloud deployment guide
- **docs/AgentOS.postman_collection.json**: Postman API collection

---

## Next Steps

1. ✅ Setup complete!
2. 🚀 Try the orchestrator at http://localhost:3000
3. 🔍 Explore agent capabilities in marketplace
4. 🔗 Share agents via public tokens
5. 🪝 Integrate with Claude/ChatGPT (optional MCP)
6. 📦 Deploy to production (when ready)

---

## Quick Links

- **Groq Keys**: https://console.groq.com/keys
- **Ollama**: https://ollama.ai
- **OpenAI Keys**: https://platform.openai.com/account/api-keys
- **Anthropic Keys**: https://console.anthropic.com/
- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8010/docs

---

Need help? Check logs or run:
```powershell
python scripts/security_check.py
```
