# API Key Authentication Guide

Complete guide for using API keys to access AgentOS agents locally.

## Overview

Users can now:
1. **Login** to get a Bearer token
2. **Buy/Subscribe** to agents to get API keys (sk-format)
3. **Use API keys** in curl commands to access agents
4. **Receive skill cards and tool metadata** with every response

```
┌─────────────────────────────────────────────────────────┐
│ User Logs In                                            │
│ GET /auth/login -> Bearer Token                         │
└────────────────┬────────────────────────────────────────┘
                 │
┌────────────────▼────────────────────────────────────────┐
│ User Buys Agent Access                                  │
│ POST /agents/buy -> API Key (sk-...)                    │
└────────────────┬────────────────────────────────────────┘
                 │
┌────────────────▼────────────────────────────────────────┐
│ Use API Key in CLI/Code                                 │
│ curl -H "X-API-Key: sk-..." http://localhost:PORT/run  │
│ Response includes: skill_card + tool metadata           │
└─────────────────────────────────────────────────────────┘
```

---

## Step 1: Login to Get Bearer Token

### Login Request
```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "Admin@1234!"
  }'
```

### Response
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "role": "admin",
  "username": "admin"
}
```

**Save the `access_token`** - you'll use this in the next step.

---

## Step 2: Buy Agent Access (Get API Key)

### Available Agents
First, see what agents are available:
```bash
curl http://localhost:8000/agents/marketplace
```

**Response:**
```json
{
  "agents": [
    {"name": "planner", "description": "Decompose tasks into subtasks"},
    {"name": "research", "description": "Research and synthesize information"},
    {"name": "code", "description": "Generate, debug, and review code"},
    {"name": "data", "description": "Analyze data and generate insights"},
    {"name": "execution", "description": "Execute tools and manage workflows"},
    {"name": "orchestrator", "description": "Master agent orchestrator"}
  ]
}
```

### Buy an Agent
```bash
# Replace <your_bearer_token> with the token from Step 1
curl -X POST http://localhost:8000/agents/buy \
  -H "Authorization: Bearer <your_bearer_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "agent_name": "code",
    "expires_in_days": 90
  }'
```

### Response - Your API Key
```json
{
  "key_id": "abc123def456",
  "api_key": "sk-abc123def456xyz789...",
  "user_id": "admin",
  "agent_name": "code",
  "created_at": "2026-04-17T10:30:45.123456",
  "expires_at": "2026-07-16T10:30:45.123456",
  "message": "Save this key securely. You won't be able to see it again."
}
```

**⚠️ IMPORTANT:** Save the `api_key` value securely. You won't be able to see it again!

---

## Step 3: Use API Key to Call Agents

### Setup Environment Variables (Optional but Recommended)

**On Linux/Mac:**
```bash
export AGENT_API_KEY="sk-abc123def456xyz789..."
export AGENT_URL="http://localhost:8003"  # Code agent
```

**On Windows (PowerShell):**
```powershell
$env:AGENT_API_KEY="sk-abc123def456xyz789..."
$env:AGENT_URL="http://localhost:8003"
```

**On Windows (Command Prompt):**
```cmd
set AGENT_API_KEY=sk-abc123def456xyz789...
set AGENT_URL=http://localhost:8003
```

### Call an Agent with API Key

**Using environment variables:**
```bash
curl -X POST $AGENT_URL/run \
  -H "X-API-Key: $AGENT_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "task": "Generate Python code to fetch JSON from an API",
    "context": {
      "language": "python",
      "action": "generate"
    }
  }'
```

**Directly in the command:**
```bash
curl -X POST http://localhost:8003/run \
  -H "X-API-Key: sk-abc123def456xyz789..." \
  -H "Content-Type: application/json" \
  -d '{
    "task": "Generate Python code to fetch JSON from an API",
    "context": {
      "language": "python",
      "action": "generate"
    }
  }'
```

### Response - With Skill Card
```json
{
  "success": true,
  "agent_name": "code",
  "task": "Generate Python code to fetch JSON from an API",
  "result": {
    "action": "generate",
    "language": "python",
    "code": "import requests\n\nresponse = requests.get('https://api.example.com/data')\ndata = response.json()\nprint(data)",
    "explanation": "...",
    "dependencies": ["requests"]
  },
  "metadata": {...},
  "skill_card": {
    "name": "Code Agent",
    "description": "Expert software engineer that generates, debugs, refactors, and reviews production-ready code in any language or framework.",
    "tools": ["code_generate", "code_debug", "code_explain", "code_refactor", "code_review", "code_test", "syntax_check", "complexity_analyze"],
    "endpoint": "/run",
    "auth_required": true,
    "version": "1.0.0",
    "status": "active",
    "capabilities": ["code generation", "debugging", "code review", "refactoring", "test generation", "documentation"]
  },
  "duration_ms": 2345.67
}
```

---

## Agent Ports & API Key Usage

| Agent | Port | Example API Key Usage |
|-------|------|----------------------|
| **Planner** | 8001 | `curl http://localhost:8001/run -H "X-API-Key: sk-..."` |
| **Research** | 8002 | `curl http://localhost:8002/run -H "X-API-Key: sk-..."` |
| **Code** | 8003 | `curl http://localhost:8003/run -H "X-API-Key: sk-..."` |
| **Data** | 8004 | `curl http://localhost:8004/run -H "X-API-Key: sk-..."` |
| **Execution** | 8005 | `curl http://localhost:8005/run -H "X-API-Key: sk-..."` |

---

## Managing Your API Keys

### List Your API Keys
```bash
curl http://localhost:8000/agents/my-keys \
  -H "Authorization: Bearer <your_bearer_token>"
```

**Response:**
```json
{
  "user_id": "admin",
  "username": "admin",
  "api_keys": [
    {
      "key_id": "abc123def456",
      "agent_name": "code",
      "created_at": "2026-04-17T10:30:45.123456",
      "expires_at": "2026-07-16T10:30:45.123456",
      "status": "active",
      "last_used": "2026-04-17T12:15:30.987654",
      "usage_count": 42
    }
  ],
  "purchased_agents": ["code", "research", "data"],
  "total_keys": 1
}
```

### Revoke an API Key
```bash
curl -X POST http://localhost:8000/agents/revoke-key \
  -H "Authorization: Bearer <your_bearer_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "key_id": "abc123def456"
  }'
```

**Response:**
```json
{
  "message": "API key revoked successfully"
}
```

---

## Complete Examples

### Example 1: Research Agent

```bash
# 1. Login
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"Admin@1234!"}' | jq -r '.access_token')

# 2. Buy research agent
API_KEY=$(curl -s -X POST http://localhost:8000/agents/buy \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"agent_name":"research","expires_in_days":90}' | jq -r '.api_key')

# 3. Use research agent
curl -X POST http://localhost:8002/run \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "task": "What are the latest developments in quantum computing?",
    "context": {"tool": "web_search"}
  }' | jq .
```

### Example 2: Code Agent in Python

```python
import requests
import json

# 1. Login
login_response = requests.post(
    "http://localhost:8000/auth/login",
    json={"username": "admin", "password": "Admin@1234!"}
)
bearer_token = login_response.json()["access_token"]

# 2. Buy code agent
buy_response = requests.post(
    "http://localhost:8000/agents/buy",
    headers={"Authorization": f"Bearer {bearer_token}"},
    json={"agent_name": "code", "expires_in_days": 90}
)
api_key = buy_response.json()["api_key"]

# 3. Use code agent
response = requests.post(
    "http://localhost:8003/run",
    headers={"X-API-Key": api_key},
    json={
        "task": "Generate a function to calculate fibonacci",
        "context": {
            "language": "python",
            "action": "generate"
        }
    }
)

result = response.json()
print(json.dumps(result, indent=2))
print(f"\nSkill Card: {json.dumps(result['skill_card'], indent=2)}")
```

### Example 3: JavaScript Example

```javascript
// 1. Login
const loginRes = await fetch('http://localhost:8000/auth/login', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    username: 'admin',
    password: 'Admin@1234!'
  })
});
const { access_token } = await loginRes.json();

// 2. Buy data agent
const buyRes = await fetch('http://localhost:8000/agents/buy', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${access_token}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    agent_name: 'data',
    expires_in_days: 90
  })
});
const { api_key } = await buyRes.json();

// 3. Use data agent
const dataRes = await fetch('http://localhost:8004/run', {
  method: 'POST',
  headers: {
    'X-API-Key': api_key,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    task: 'Analyze sales data trends',
    context: {
      tool: 'data_analyze'
    }
  })
});
const result = await dataRes.json();
console.log(JSON.stringify(result, null, 2));
```

---

## Error Handling

### No API Key Provided
```bash
curl -X POST http://localhost:8003/run \
  -H "Content-Type: application/json" \
  -d '{"task": "test"}'
```

**Response:** 401 Unauthorized (will fall back to Bearer token auth)

### Invalid API Key
```bash
curl -X POST http://localhost:8003/run \
  -H "X-API-Key: sk-invalid123..." \
  -H "Content-Type: application/json" \
  -d '{"task": "test"}'
```

**Response:**
```json
{
  "detail": "Invalid or expired API key. Use: X-API-Key: sk-..."
}
```

### Wrong Agent for API Key
```bash
# Using code agent key on research agent
curl -X POST http://localhost:8002/run \
  -H "X-API-Key: sk-code-agent-key..." \
  -H "Content-Type: application/json" \
  -d '{"task": "test"}'
```

**Response:**
```json
{
  "detail": "This API key is for code agent, not research"
}
```

### Expired API Key
```bash
# If API key expires_at has passed
curl -X POST http://localhost:8003/run \
  -H "X-API-Key: sk-expired-key..." \
  -H "Content-Type: application/json" \
  -d '{"task": "test"}'
```

**Response:**
```json
{
  "detail": "Invalid or expired API key. Use: X-API-Key: sk-..."
}
```

---

## Security Best Practices

1. **Never commit API keys** to version control
2. **Use environment variables** to store API keys
3. **Rotate keys regularly** (revoke old ones, create new ones)
4. **Limit key duration** (use expires_in_days parameter)
5. **Monitor usage** via `/agents/my-keys` endpoint
6. **Revoke immediately** if key is compromised

---

## Frontend Integration

The React frontend can be updated to:

1. **Login view** - Get Bearer token
2. **Marketplace view** - Buy agents and display API keys (one-time)
3. **Agent dashboard** - List purchased agents
4. **Test view** - Make API calls with API key to test agents

Example React component structure:
```tsx
// 1. Login Component
<LoginForm onSuccess={handleToken} />

// 2. Marketplace Component
<AgentMarketplace token={token} onBuy={handleBuyAgent} />

// 3. API Key Display (one-time)
<APIKeyModal show={showKeyModal} apiKey={newKey} />

// 4. My Keys Document
<MyKeysPage token={token} />

// 5. Test Agent
<AgentTest apiKey={selectedKey} agentPort={agentPort} />
```

---

## Troubleshooting

### Can't login?
- Check username/password (default: admin/Admin@1234!)
- Ensure auth service is running on port 8000
- Check logs: `curl http://localhost:8000/health`

### Can't buy agent?
- Ensure you have a valid Bearer token (not expired)
- Ensure agent name is correct (see /agents/marketplace)
- Check you're using correct Authorization header format

### API key not working?
- Ensure key hasn't expired (check expires_at)
- Ensure key hasn't been revoked
- Ensure using correct agent (agent_name matches agent you're calling)
- Check X-API-Key header format: `X-API-Key: sk-...`
- Verify agent is running on correct port

### "Agent not running on port X"?
- Start all agents: `bash scripts/start-local.sh`
- Check agent status: `curl http://localhost:800X/health`

---

## API Reference

### Auth Endpoints

| Method | Endpoint | Purpose | Auth |
|--------|----------|---------|------|
| POST | `/auth/login` | Login and get Bearer token | None |
| POST | `/auth/register` | Register new user | None |
| POST | `/auth/refresh` | Refresh Bearer token | Cookie |
| POST | `/auth/logout` | Logout | Cookie |
| GET | `/agents/marketplace` | List available agents | None |
| POST | `/agents/buy` | Buy agent access (gen API key) | Bearer |
| GET | `/agents/my-keys` | List your API keys | Bearer |
| POST | `/agents/revoke-key` | Revoke an API key | Bearer |

### Agent Endpoints

| Method | Endpoint | Purpose | Auth |
|--------|----------|---------|------|
| GET | `/{port}/health` | Agent health check | None |
| GET | `/{port}/card` | Agent skill card metadata | None |
| POST | `/{port}/run` | Call agent | API Key or Bearer |

---

For more help, see [MCP_SKILL_CARDS.md](MCP_SKILL_CARDS.md) for MCP integration.
