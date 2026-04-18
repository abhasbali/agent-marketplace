# API Key Quick Reference

## 🚀 Quick Start (60 seconds)

### Option 1: Automated Setup (Recommended)
```bash
bash scripts/setup-api-key.sh      # Linux/Mac
# or
.\scripts\setup-api-key.bat        # Windows
```
This will:
1. ✅ Ask you to login
2. ✅ Show available agents
3. ✅ Buy an agent and generate API key
4. ✅ Test the agent with your new key
5. ✅ Save to .env file (optional)

---

## 🔧 Manual Setup

### 1️⃣ Login (Get Bearer Token)
```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"Admin@1234!"}'
```
Response: `{"access_token": "eyJ...", ...}`

**Save the `access_token`**

---

### 2️⃣ Buy Agent (Generate API Key)
```bash
BEARER_TOKEN="eyJ..."  # From step 1

curl -X POST http://localhost:8000/agents/buy \
  -H "Authorization: Bearer $BEARER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"agent_name":"code","expires_in_days":90}'
```
Response: `{"api_key": "sk-abc123...", ...}`

**Save the `api_key`** - You won't see it again!

---

### 3️⃣ Use API Key (Call Agent)
```bash
API_KEY="sk-abc123..."  # From step 2
AGENT_PORT=8003         # Code agent

curl -X POST http://localhost:$AGENT_PORT/run \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"task":"Write a Python function","context":{"language":"python","action":"generate"}}'
```

Response includes: `result` + `skill_card` + metadata

---

## 📋 Common Commands

### List Available Agents
```bash
curl http://localhost:8000/agents/marketplace
```

### List Your API Keys
```bash
curl http://localhost:8000/agents/my-keys \
  -H "Authorization: Bearer <bearer_token>"
```

### Revoke an API Key
```bash
curl -X POST http://localhost:8000/agents/revoke-key \
  -H "Authorization: Bearer <bearer_token>" \
  -H "Content-Type: application/json" \
  -d '{"key_id":"abc123"}'
```

---

## 🎯 Agent Ports

| Agent | Port | Example |
|-------|------|---------|
| Planner | 8001 | `curl http://localhost:8001/run -H "X-API-Key: sk-..."` |
| Research | 8002 | `curl http://localhost:8002/run -H "X-API-Key: sk-..."` |
| Code | 8003 | `curl http://localhost:8003/run -H "X-API-Key: sk-..."` |
| Data | 8004 | `curl http://localhost:8004/run -H "X-API-Key: sk-..."` |
| Execution | 8005 | `curl http://localhost:8005/run -H "X-API-Key: sk-..."` |

---

## 💾 Environment Variables (Optional)

Save to `~/.bashrc` or `~/.zshrc`:
```bash
export AGENT_API_KEY="sk-abc123..."
export AGENT_URL="http://localhost:8003"
```

Then use in commands:
```bash
curl -X POST $AGENT_URL/run \
  -H "X-API-Key: $AGENT_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"task":"Your task here"}'
```

---

## 🐍 Python Example

```python
import requests
import json

# 1. Login
resp = requests.post('http://localhost:8000/auth/login',
    json={'username': 'admin', 'password': 'Admin@1234!'}
)
bearer = resp.json()['access_token']

# 2. Buy agent
resp = requests.post('http://localhost:8000/agents/buy',
    headers={'Authorization': f'Bearer {bearer}'},
    json={'agent_name': 'code', 'expires_in_days': 90}
)
api_key = resp.json()['api_key']

# 3. Call agent
resp = requests.post('http://localhost:8003/run',
    headers={'X-API-Key': api_key},
    json={'task': 'Write a function', 'context': {}}
)
print(json.dumps(resp.json(), indent=2))
```

---

## 🌐 JavaScript Example

```javascript
// 1. Login
const loginRes = await fetch('http://localhost:8000/auth/login', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({username: 'admin', password: 'Admin@1234!'})
});
const bearer = (await loginRes.json()).access_token;

// 2. Buy agent
const buyRes = await fetch('http://localhost:8000/agents/buy', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${bearer}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({agent_name: 'code', expires_in_days: 90})
});
const api_key = (await buyRes.json()).api_key;

// 3. Call agent
const agentRes = await fetch('http://localhost:8003/run', {
  method: 'POST',
  headers: {
    'X-API-Key': api_key,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({task: 'Write a function', context: {}})
});
const result = await agentRes.json();
console.log(JSON.stringify(result, null, 2));
```

---

## ⚠️ Error Messages

| Error | Cause | Solution |
|-------|-------|----------|
| `Invalid username or password` | Wrong credentials | Use admin/Admin@1234! |
| `Invalid or expired API key` | Bad key or expired | Get new key with /agents/buy |
| `This API key is for code agent` | Using wrong key | Use key for the agent port |
| `401 Unauthorized` | Missing Bearer token | Use Authorization header |

---

## 🔐 Security Tips

✅ **DO:**
- Store API keys in `.env` files (add to .gitignore)
- Use environment variables in production
- Rotate keys periodically
- Revoke keys when compromised
- Monitor key usage via /agents/my-keys

❌ **DON'T:**
- Commit API keys to Git
- Share API keys in chat/email
- Use in client-side JavaScript (exposed to users)
- Keep keys longer than needed

---

## 📚 Full Documentation

For complete information, see:
- [API_KEY_GUIDE.md](API_KEY_GUIDE.md) - Complete user guide with all details
- [API_KEY_IMPLEMENTATION.md](API_KEY_IMPLEMENTATION.md) - Technical implementation details

---

## 🆘 Troubleshooting

### Can't login?
```bash
curl http://localhost:8000/health
# Should return: {"status": "healthy", "service": "auth-service", ...}
```

### Can't buy agent?
- Check Bearer token is valid
- Check agent name is correct
- Try: `curl http://localhost:8000/agents/marketplace`

### Can't call agent?
- Check API key is correct
- Check agent is running: `curl http://localhost:800X/health`
- Check X-API-Key header format: `X-API-Key: sk-...`

### Lost API key?
Generate a new one:
```bash
curl -X POST http://localhost:8000/agents/buy \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"agent_name":"code"}'
```

---

**Questions?** See [API_KEY_GUIDE.md](API_KEY_GUIDE.md) for detailed examples.
