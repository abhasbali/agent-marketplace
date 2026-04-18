# Public API Access & Agent Sharing Guide

## Overview

The AgentOS platform supports multiple ways to share agents with public users:

1. **URL-based public access** - Share direct links with JWT tokens
2. **Public API endpoints** - No auth required for discovery
3. **Authenticated access** - JWT tokens for secure access
4. **MCP Integration** (optional) - Integrate with Claude, ChatGPT, and other AI tools

---

## 1. Public Agent Discovery

### Endpoint
```
GET /agents/discover
```

### Usage (No authentication required)
```bash
curl http://localhost:8010/agents/discover
```

### Response
```json
{
  "agents": [
    {
      "name": "Orchestrator",
      "description": "Central coordination brain...",
      "tools": ["task_decomposition", "agent_delegation", ...],
      "endpoint": "/orchestrator",
      "auth_required": false,
      "version": "1.0.0",
      "status": "active",
      "public_url": "/agents/public/orchestrator"
    },
    {
      "name": "Planner Agent",
      "description": "Task decomposition and planning",
      ...
    }
  ],
  "total": 7,
  "public_access_enabled": true
}
```

---

## 2. Public Orchestrator Access

### Direct Public Endpoint
```
POST /agents/public/orchestrator
```

**No authentication required!**

### Usage Examples

#### PowerShell
```powershell
$body = @{
    query = "What is the capital of France?"
    context = @{}
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8010/agents/public/orchestrator" `
  -Method POST `
  -Body $body `
  -ContentType "application/json" | Select-Object -ExpandProperty Content
```

#### cURL
```bash
curl -X POST http://localhost:8010/agents/public/orchestrator \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the capital of France?"}'
```

#### JavaScript/Node.js
```javascript
const response = await fetch('http://localhost:8010/agents/public/orchestrator', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    query: "What is the capital of France?",
    context: {},
    parallel: true
  })
});

const result = await response.json();
console.log(result.final_answer);
```

#### Python
```python
import requests
import json

response = requests.post(
    'http://localhost:8010/agents/public/orchestrator',
    json={
        'query': 'What is the capital of France?',
        'context': {},
        'parallel': True
    }
)

print(json.dumps(response.json(), indent=2))
```

### Response
```json
{
  "success": true,
  "query": "What is the capital of France?",
  "final_answer": "The capital of France is Paris, a city renowned for...",
  "steps_taken": [
    {
      "step": 1,
      "agent": "planner",
      "task": "Decompose user query",
      "success": true,
      "duration_ms": 245
    },
    {
      "step": 2,
      "agent": "research",
      "task": "Research France's capital",
      "success": true,
      "duration_ms": 1821
    },
    {
      "step": 3,
      "agent": "orchestrator (synthesis)",
      "task": "Synthesize and format final response",
      "success": true,
      "duration_ms": 156
    }
  ],
  "agents_used": ["planner", "research"],
  "total_duration_ms": 2489,
  "session_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

---

## 3. Public Token Generation (Shareable URLs)

### Generate Token
```
GET /agents/public/token?agent=orchestrator&hours=24
```

### Usage Example
```bash
curl http://localhost:8010/agents/public/token?agent=orchestrator&hours=24
```

### Response
```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "agent": "orchestrator",
  "public_url": "https://your-domain.com/agent/orchestrator?token=eyJhbGci...",
  "expires_in_hours": 24,
  "created_at": 1704067200.123
}
```

### Share the URL
```
Share this with public users:
https://your-domain.com/agent/orchestrator?token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

The frontend will automatically:
1. Extract token from URL
2. Verify token validity
3. Grant access to the agent
4. Show in UI which agent they have access to

---

## 4. Generic Public Agent Access

### Endpoint
```
POST /agents/public/access
```

### Usage
```bash
curl -X POST http://localhost:8010/agents/public/access \
  -H "Content-Type: application/json" \
  -d '{
    "agent": "orchestrator",
    "query": "Your question here",
    "context": {}
  }'
```

### Request Body
```json
{
  "agent": "orchestrator",           // Which agent to use
  "query": "Your question",          // For orchestrator
  "task": "Task description",        // For other agents
  "context": {                       // Optional context
    "key": "value"
  },
  "parallel": true                   // Optional, for orchestrator
}
```

---

## 5. Public Health Check

### Check if Public Access is Available
```
GET /agents/public/orchestrator/health
```

### Usage
```bash
curl http://localhost:8010/agents/public/orchestrator/health
```

### Response
```json
{
  "status": "available",
  "public_access": true,
  "authentication_required": false,
  "endpoint": "/agents/public/orchestrator"
}
```

---

## 6. Authentication (Optional)

For production, you can add authentication to public endpoints:

### With JWT Token
```bash
TOKEN=$(curl -s -X POST http://localhost:8000/login \
  -d "username=user1&password=User@1234!" | jq -r '.access_token')

curl -X POST http://localhost:8010/agents/public/orchestrator \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "Your question"}'
```

### Login First
```
POST /login
Content-Type: application/x-www-form-urlencoded

username=admin&password=Admin@1234!
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "role": "admin",
  "username": "admin"
}
```

---

## 7. MCP (Model Context Protocol) Integration

### What is MCP?

MCP allows you to integrate AgentOS agents as "tools" in:
- ✓ Claude (claude.ai, Claude API)
- ✓ ChatGPT (custom GPTs, API)
- ✓ Other AI assistants
- ✓ Local LLMs

### Example: Using Orchestrator in Claude

**In Claude:**

> I have integrated an Agent Orchestrator tool. It can answer complex multi-step questions by decomposing tasks and using specialized agents. Can you use it to research and synthesize information about renewable energy trends in 2024?

Claude would then call your orchestrator endpoint to get the answer.

### Setting Up MCP

#### 1. Install MCP SDK
```bash
pip install mcp
```

#### 2. Create MCP Server (Optional - Basic Example)
```python
# mcp_server.py
from mcp.server import Server
import httpx
import json

app = Server("agentOS-orchestrator")

@app.tool()
async def query_orchestrator(question: str) -> dict:
    """Query the AgentOS Orchestrator with a complex question."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8010/agents/public/orchestrator",
            json={"query": question}
        )
        return response.json()

if __name__ == "__main__":
    app.run()
```

#### 3. Connect to Claude (Via API)
```python
from anthropic import Anthropic

client = Anthropic()

tools = [
    {
        "name": "query_orchestrator",
        "description": "Ask the AgentOS Orchestrator to solve complex tasks using multiple specialized agents",
        "input_schema": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "The question or task to solve"
                }
            },
            "required": ["question"]
        }
    }
]

def process_tool_call(tool_name: str, tool_input: dict) -> str:
    if tool_name == "query_orchestrator":
        import httpx
        response = httpx.post(
            "http://localhost:8010/agents/public/orchestrator",
            json={"query": tool_input["question"]}
        )
        return json.dumps(response.json())
    return "Unknown tool"

messages = [
    {"role": "user", "content": "Research the latest AI trends and synthesize findings"}
]

response = client.messages.create(
    model="claude-3-opus-20240229",
    max_tokens=2048,
    tools=tools,
    messages=messages
)

# Process tool calls in a loop
while response.stop_reason == "tool_use":
    tool_use = next(b for b in response.content if b.type == "tool_use")
    tool_result = process_tool_call(tool_use.name, tool_use.input)
    
    messages.append({"role": "assistant", "content": response.content})
    messages.append({
        "role": "user",
        "content": [
            {
                "type": "tool_result",
                "tool_use_id": tool_use.id,
                "content": tool_result
            }
        ]
    })
    
    response = client.messages.create(
        model="claude-3-opus-20240229",
        max_tokens=2048,
        tools=tools,
        messages=messages
    )

final_response = next(
    (b.text for b in response.content if hasattr(b, 'text')),
    "No response"
)
print(final_response)
```

---

## 8. Frontend Integration

### Add to Frontend (.env)
```
VITE_PUBLIC_API_URL=http://localhost:8010
VITE_PUBLIC_AGENTS=true
```

### React Component Example
```jsx
import React, { useState } from 'react';
import { useSearchParams } from 'react-router-dom';

export function PublicAgentAccess() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');
  const [query, setQuery] = useState('');
  const [response, setResponse] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    
    try {
      const headers = {
        'Content-Type': 'application/json',
      };
      if (token) {
        headers['Authorization'] = `Bearer ${token}`;
      }
      
      const res = await fetch('http://localhost:8010/agents/public/orchestrator', {
        method: 'POST',
        headers,
        body: JSON.stringify({ query })
      });
      
      const data = await res.json();
      setResponse(data);
    } catch (error) {
      console.error('Error:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      {token && <p className="auth-badge">✓ Authorized</p>}
      
      <form onSubmit={handleSubmit}>
        <textarea
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ask me anything..."
        />
        <button type="submit" disabled={loading}>
          {loading ? 'Processing...' : 'Ask Agent'}
        </button>
      </form>
      
      {response && (
        <div className="response">
          <h3>Response</h3>
          <p>{response.final_answer}</p>
          <details>
            <summary>Execution Details ({response.agents_used.length} agents, {response.total_duration_ms}ms)</summary>
            <pre>{JSON.stringify(response.steps_taken, null, 2)}</pre>
          </details>
        </div>
      )}
    </div>
  );
}
```

---

## 9. Rate Limiting & Security

### Configure Rate Limiting (.env)
```env
# Per endpoint rate limiting
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW=60    # seconds
PUBLIC_TOKEN_EXPIRY_HOURS=24
```

### Best Practices
- ✓ Always use HTTPS in production
- ✓ Rotate JWT secrets regularly
- ✓ Limit token expiration time
- ✓ Monitor public endpoint usage
- ✓ Set up rate limiting
- ✓ Use different scopes for public vs. authenticated
- ✓ Log all public access for audit trails

---

## 10. Deployment Checklist

For production deployment:

- [ ] Update CORS_ORIGINS in .env
- [ ] Change JWT_SECRET_KEY to secure random value
- [ ] Change ADMIN_PASSWORD
- [ ] Set appropriate PUBLIC_TOKEN_EXPIRY_HOURS
- [ ] Enable HTTPS/TLS on all endpoints
- [ ] Set rate limits appropriately
- [ ] Configure monitoring and alerting
- [ ] Set up API logging and audit trails
- [ ] Review security_check.py script
- [ ] Test rate limiting under load

---

## Examples & Use Cases

### 1. Customer Support Chatbot
Use public orchestrator as backend for support queries

### 2. Research Tool
Share with colleagues for collaborative research

### 3. Code Review Assistant
Generate public tokens for team members

### 4. AI Assistant Integration
Connect to Claude/ChatGPT for augmented capabilities

### 5. Mobile App Backend
Use public endpoints for mobile application

---

## Troubleshooting

### Public endpoint returns 404
- Check if PUBLIC_AGENT_ACCESS=true in .env
- Verify orchestrator service is running on port 8010

### Token generation fails
- Verify JWT_SECRET_KEY is set in .env
- Check logs for auth service issues
- Test login endpoint: POST /login

### CORS errors
- Add your domain to CORS_ORIGINS in .env
- Restart services after changing CORS_ORIGINS
- Check browser console for specific origin errors

### Rate limited
- Check RATE_LIMIT_REQUESTS and RATE_LIMIT_WINDOW settings
- Wait before retrying
- Contact admin for override if needed

---

## Support & Resources

- **Swagger UI**: http://localhost:8010/docs
- **Integration Tests**: `python scripts/test_integration.py`
- **Security Audit**: `python scripts/security_check.py`
- **Postman Collection**: `docs/AgentOS.postman_collection.json`
