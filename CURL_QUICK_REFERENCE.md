# API Key Authentication - Quick Reference Guide

## Windows PowerShell Curl Usage

### 1. Register User
```powershell
$body = @{
    username = "john_doe"
    email = "john@example.com"
    password = "SecurePass123"
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8000/auth/register" `
    -Method POST `
    -Headers @{"Content-Type"="application/json"} `
    -Body $body | Select-Object -ExpandProperty Content | ConvertFrom-Json
```

### 2. Login (Get Bearer Token)
```powershell
$body = @{
    username = "john_doe"
    password = "SecurePass123"
} | ConvertTo-Json

$response = Invoke-WebRequest -Uri "http://localhost:8000/auth/login" `
    -Method POST `
    -Headers @{"Content-Type"="application/json"} `
    -Body $body | Select-Object -ExpandProperty Content | ConvertFrom-Json

# Save token for next steps
$token = $response.access_token
echo "Token: $token"
```

### 3. Buy API Key
```powershell
$body = @{
    agent_name = "research"
    expires_in_days = 90
} | ConvertTo-Json

$response = Invoke-WebRequest -Uri "http://localhost:8000/agents/buy" `
    -Method POST `
    -Headers @{
        "Authorization" = "Bearer $token"
        "Content-Type" = "application/json"
    } `
    -Body $body | Select-Object -ExpandProperty Content | ConvertFrom-Json

# Save API key
$apiKey = $response.api_key
echo "API Key: $apiKey"
echo "Agent: $($response.agent_name)"
echo "Expires: $($response.expires_at)"
```

### 4. List Your API Keys
```powershell
$response = Invoke-WebRequest -Uri "http://localhost:8000/agents/my-keys" `
    -Method GET `
    -Headers @{"Authorization" = "Bearer $token"} | Select-Object -ExpandProperty Content | ConvertFrom-Json

$response.api_keys | Format-Table -AutoSize
```

### 5. Call Agent with API Key
```powershell
$body = @{
    task = "Plan a study program"
    context = @{}
} | ConvertTo-Json

$response = Invoke-WebRequest -Uri "http://localhost:8002/run" `
    -Method POST `
    -Headers @{
        "X-API-Key" = "$apiKey"
        "Content-Type" = "application/json"
    } `
    -Body $body | Select-Object -ExpandProperty Content | ConvertFrom-Json

# Display response
$response | ConvertTo-Json -Depth 10
```

### 6. Verify API Key (Auth Service)
```powershell
$body = @{
    api_key = "$apiKey"
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8000/agents/verify-key" `
    -Method POST `
    -Headers @{"Content-Type"="application/json"} `
    -Body $body | Select-Object -ExpandProperty Content | ConvertFrom-Json
```

### 7. Revoke API Key
```powershell
$body = @{
    key_id = "9cdd4b846338ed17"  # Get from my-keys endpoint
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8000/agents/revoke-key" `
    -Method POST `
    -Headers @{
        "Authorization" = "Bearer $token"
        "Content-Type" = "application/json"
    } `
    -Body $body | Select-Object -ExpandProperty Content
```

---

## Agent Ports

| Agent | Port |
|-------|------|
| Planner | 8001 |
| Research | 8002 |
| Code | 8003 |
| Data | 8004 |
| Execution | 8005 |

---

## Complete Script Example

```powershell
# Color output helper
function Show-Result {
    param([string]$Title, [object]$Result)
    Write-Host "`n========== $Title ==========" -ForegroundColor Cyan
    $Result | ConvertTo-Json -Depth 10 | Write-Host -ForegroundColor Green
}

# 1. Register
$registerBody = @{
    username = "testuser_$(Get-Random)"
    email = "test_$(Get-Random)@example.com"
    password = "TestPass123456"
} | ConvertTo-Json

$registerResp = Invoke-WebRequest -Uri "http://localhost:8000/auth/register" `
    -Method POST `
    -Headers @{"Content-Type"="application/json"} `
    -Body $registerBody | ConvertFrom-Json

Show-Result "User Registered" $registerResp

# 2. Login
$loginBody = @{
    username = $registerResp.username
    password = "TestPass123456"
} | ConvertTo-Json

$loginResp = Invoke-WebRequest -Uri "http://localhost:8000/auth/login" `
    -Method POST `
    -Headers @{"Content-Type"="application/json"} `
    -Body $loginBody | ConvertFrom-Json

Show-Result "Login Successful" @{
    token = "$($loginResp.access_token.Substring(0, 30))..."
    expires_in = "$($loginResp.expires_in) seconds"
}

$token = $loginResp.access_token

# 3. Buy API Key
$buyBody = @{
    agent_name = "research"
    expires_in_days = 90
} | ConvertTo-Json

$buyResp = Invoke-WebRequest -Uri "http://localhost:8000/agents/buy" `
    -Method POST `
    -Headers @{
        "Authorization" = "Bearer $token"
        "Content-Type" = "application/json"
    } `
    -Body $buyBody | ConvertFrom-Json

Show-Result "API Key Purchased" @{
    key = $buyResp.api_key
    agent = $buyResp.agent_name
    expires = $buyResp.expires_at
}

$apiKey = $buyResp.api_key

# 4. List Keys
$keysResp = Invoke-WebRequest -Uri "http://localhost:8000/agents/my-keys" `
    -Method GET `
    -Headers @{"Authorization" = "Bearer $token"} | ConvertFrom-Json

Show-Result "My API Keys" @{
    total_keys = $keysResp.total_keys
    keys = $keysResp.api_keys
}

# 5. Call Agent
$runBody = @{
    task = "List the top 5 Python libraries for data science"
    context = @{}
} | ConvertTo-Json

Write-Host "`n========== Calling Research Agent ==========" -ForegroundColor Cyan
Write-Host "Task: List the top 5 Python libraries for data science" -ForegroundColor Yellow

$runResp = Invoke-WebRequest -Uri "http://localhost:8002/run" `
    -Method POST `
    -Headers @{
        "X-API-Key" = $apiKey
        "Content-Type" = "application/json"
    } `
    -Body $runBody -TimeoutSec 60 | ConvertFrom-Json

Show-Result "Agent Response" $runResp
```

---

## Troubleshooting

### "Bad hostname" Error
This usually means curl is trying to parse the command incorrectly. Use `Invoke-WebRequest` instead (PowerShell's native HTTP client).

### "Unauthorized" / "Invalid API Key"
- Check that you're using the correct API key (starts with `sk-`)
- Make sure the key hasn't expired
- Verify the key is for the correct agent
- Keys are shown only once at creation - save it!

### "Cannot connect to localhost:8000"
- Make sure auth service is running: `python -m auth_service.main`
- Check that no other service is using port 8000

### "Cannot connect to agent (8002, 8003, etc.)"
- Make sure agents are running: `powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1`
- Check the correct port for your agent

### "Read timeout"
- LLM is processing the request (could take 10-30 seconds)
- Use longer timeout: `-TimeoutSec 60`

---

## Environment Variables (Optional)

Add to `.env` file for convenience:

```bash
AUTH_SERVICE_URL=http://localhost:8000
RESEARCH_AGENT_URL=http://localhost:8002
CODE_AGENT_URL=http://localhost:8003
DATA_AGENT_URL=http://localhost:8004
EXECUTION_AGENT_URL=http://localhost:8005
PLANNER_AGENT_URL=http://localhost:8001
```

---

## Key Notes

1. **Bearer Token** (from `/auth/login`)
   - Use in `Authorization: Bearer <token>` header
   - 30-minute expiry
   - Required for: `/agents/buy`, `/agents/my-keys`, `/agents/revoke-key`

2. **API Key** (from `/agents/buy`)
   - Use in `X-API-Key: <key>` header
   - Starts with `sk-`
   - Required for: `/run` and other agent endpoints
   - Shown only once at creation - SAVE IT!

3. **Agent Names**
   - `research`, `code`, `data`, `execution`, `planner`
   - Key must match the agent you're calling

---

Last Updated: April 17, 2026
