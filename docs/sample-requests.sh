# ============================================================
# Sample API Requests — Multi-Agent Platform
# Use with curl or import into Postman / Insomnia
# ============================================================

BASE_URL="http://localhost"
AUTH_URL="http://localhost:8000"
ORCH_URL="http://localhost:8010"

# ─── 1. Login & get token ────────────────────────────────────
echo "=== Login ==="
TOKEN_RESPONSE=$(curl -s -X POST "$AUTH_URL/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "Admin@1234!"}')
echo "$TOKEN_RESPONSE" | jq .

TOKEN=$(echo "$TOKEN_RESPONSE" | jq -r '.access_token')
echo "TOKEN: $TOKEN"

# ─── 2. Orchestrate a complex query ──────────────────────────
echo ""
echo "=== Orchestrator: Complex Query ==="
curl -s -X POST "$ORCH_URL/run" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "query": "Research transformer architecture and write a minimal Python implementation",
    "context": {},
    "parallel": false
  }' | jq '{
    success: .success,
    final_answer: (.final_answer | .[0:300]),
    agents_used: .agents_used,
    total_duration_ms: .total_duration_ms
  }'

# ─── 3. Planner Agent ────────────────────────────────────────
echo ""
echo "=== Planner Agent ==="
curl -s -X POST "http://localhost:8001/run" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "task": "Build a full-stack e-commerce application with auth, products, and payments",
    "context": {}
  }' | jq '.result'

# ─── 4. Research Agent ───────────────────────────────────────
echo ""
echo "=== Research Agent ==="
curl -s -X POST "http://localhost:8002/run" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "task": "Explain the key differences between BERT, GPT, and T5 language models",
    "context": {"tool": "compare"}
  }' | jq '{
    summary: .result.summary,
    confidence: .result.confidence_level,
    key_findings: .result.key_findings
  }'

# ─── 5. Code Agent ───────────────────────────────────────────
echo ""
echo "=== Code Agent: Generate ==="
curl -s -X POST "http://localhost:8003/run" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "task": "Write a Python class for a thread-safe LRU cache with TTL support",
    "context": {"language": "python", "action": "generate"}
  }' | jq '{
    language: .result.language,
    explanation: .result.explanation,
    code: (.result.code | .[0:200])
  }'

# ─── 6. Code Agent: Debug ────────────────────────────────────
echo ""
echo "=== Code Agent: Debug ==="
curl -s -X POST "http://localhost:8003/run" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "task": "Debug this recursive function that causes a stack overflow",
    "context": {
      "language": "python",
      "action": "debug",
      "existing_code": "def fib(n):\n    return fib(n-1) + fib(n-2)"
    }
  }' | jq '.result.explanation'

# ─── 7. Data Agent ───────────────────────────────────────────
echo ""
echo "=== Data Agent ==="
curl -s -X POST "http://localhost:8004/run" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "task": "Design a schema and SQL queries for an e-commerce analytics dashboard",
    "context": {
      "tool": "sql_generate",
      "dataset": {"tables": ["orders", "users", "products", "events"]}
    }
  }' | jq '{
    analysis_type: .result.analysis_type,
    sql_query: .result.sql_query,
    insights: .result.insights
  }'

# ─── 8. Execution Agent ──────────────────────────────────────
echo ""
echo "=== Execution Agent ==="
curl -s -X POST "http://localhost:8005/run" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "task": "Check system resources and list running Python processes",
    "context": {
      "tool": "shell_execute",
      "command": "ps aux | grep python | head -20"
    }
  }' | jq '.result.execution_result'

# ─── 9. Check all agent statuses ─────────────────────────────
echo ""
echo "=== Agent Statuses ==="
curl -s "$ORCH_URL/agents/status" \
  -H "Authorization: Bearer $TOKEN" | jq .

# ─── 10. Get all agent cards ─────────────────────────────────
echo ""
echo "=== Agent Cards (Marketplace) ==="
curl -s "$ORCH_URL/agents/cards" \
  -H "Authorization: Bearer $TOKEN" | jq '[.[] | {name: .name, tools: .tools, endpoint: .endpoint}]'

# ─── 11. Refresh token ───────────────────────────────────────
echo ""
echo "=== Refresh Token ==="
curl -s -X POST "$AUTH_URL/auth/refresh" \
  -H "Content-Type: application/json" \
  --cookie "refresh_token=YOUR_REFRESH_TOKEN_HERE" | jq '{access_token: (.access_token | .[0:50] + "..."), role: .role}'

# ─── 12. Parallel orchestration ──────────────────────────────
echo ""
echo "=== Parallel Query ==="
curl -s -X POST "$ORCH_URL/run" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "query": "Give me both Python code for sentiment analysis AND research on NLP techniques",
    "parallel": true
  }' | jq '{
    success: .success,
    agents_used: .agents_used,
    steps: [.steps_taken[] | {agent: .agent, success: .success}]
  }'
