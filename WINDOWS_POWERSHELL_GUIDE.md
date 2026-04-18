# SOLUTION: Fixing Your curl Command Issue

## Your Original Command Problem

```bash
curl -X POST http://localhost:8001/run \
  -H "X-API-Key: sk-UnozY5qYHTq8XOn6KmERAp0lU3ol45thxNVebU-lCzg" \
  -H "Content-Type: application/json" \
  -d '{"task":"Plan a study program"}'
```

**Error:** `curl: (3) URL rejected: Bad hostname`

---

## Root Cause

Windows PowerShell **doesn't interpret backslash (`\`) as line continuation**. 

In bash/Linux, the backslash at the end of a line means "continue on the next line." In Windows Command Prompt and PowerShell, this is interpreted literally, causing the command parser to fail.

---

## ✅ SOLUTION: Use Single-Line Command in PowerShell

### Option 1: PowerShell - Single Line (Recommended)
```powershell
curl -X POST http://localhost:8002/run `
  -H "X-API-Key: sk-XnpuYd_WMrWRsK1vJxgVoN10C58BxTKoNTuSeNuY3Vw" `
  -H "Content-Type: application/json" `
  -d '{"task":"Plan a study program"}'
```

**Note:** Use backtick (`` ` ``) for line continuation in PowerShell, not backslash (`\`)

### Option 2: PowerShell - Proper Cmdlet (Best Practice)
```powershell
$headers = @{
    "X-API-Key" = "sk-XnpuYd_WMrWRsK1vJxgVoN10C58BxTKoNTuSeNuY3Vw"
    "Content-Type" = "application/json"
}

$body = @{
    task = "Plan a study program"
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8002/run" `
    -Method POST `
    -Headers $headers `
    -Body $body
```

### Option 3: Save to File (If Using curl.exe)
```powershell
# Create request.json
@{
    task = "Plan a study program"
} | ConvertTo-Json | Out-File request.json -Encoding UTF8

# Run curl (note the correct port 8002 for research agent)
curl.exe -X POST http://localhost:8002/run `
  -H "X-API-Key: sk-XnpuYd_WMrWRsK1vJxgVoN10C58BxTKoNTuSeNuY3Vw" `
  -H "Content-Type: application/json" `
  -d @request.json
```

---

## ⚠️ Other Issues in Your Original Command

### Issue 1: Wrong Port
- You used: `http://localhost:8001/run` (Planner agent)
- Should use: `http://localhost:8002/run` (Research agent)
- Key was generated for: **research** agent

### Issue 2: API Key No Longer Valid
- The key you showed: `sk-UnozY5qYHTq8XOn6KmERAp0lU3ol45thxNVebU-lCzg`
- Was lost when auth service restarted (in-memory storage)
- New valid key: `sk-XnpuYd_WMrWRsK1vJxgVoN10C58BxTKoNTuSeNuY3Vw`
- Generated at: 2026-04-17 07:08:39
- Expires at: 2026-07-16 01:38:39

### Issue 3: JSON Parsing
- Your JSON syntax was correct
- Issue was the curl command parsing, not JSON

---

## 📋 Complete Working Examples

### Get Fresh API Key
```powershell
# 1. Register
$registerBody = @{
    username = "testuser123"
    email = "testuser123@example.com"
    password = "TestPass123"
} | ConvertTo-Json

$userResp = Invoke-WebRequest -Uri "http://localhost:8000/auth/register" `
    -Method POST `
    -Headers @{"Content-Type"="application/json"} `
    -Body $registerBody | ConvertFrom-Json

# 2. Login
$loginBody = @{
    username = "testuser123"
    password = "TestPass123"
} | ConvertTo-Json

$loginResp = Invoke-WebRequest -Uri "http://localhost:8000/auth/login" `
    -Method POST `
    -Headers @{"Content-Type"="application/json"} `
    -Body $loginBody | ConvertFrom-Json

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

$apiKey = $buyResp.api_key
Write-Host "Your new API key: $apiKey" -ForegroundColor Green
```

### Use the API Key with Research Agent
```powershell
# Using the API key from the previous step
$runBody = @{
    task = "Plan a study program"
    context = @{}
} | ConvertTo-Json

$response = Invoke-WebRequest -Uri "http://localhost:8002/run" `
    -Method POST `
    -Headers @{
        "X-API-Key" = "$apiKey"
        "Content-Type" = "application/json"
    } `
    -Body $runBody `
    -TimeoutSec 60

$response.Content | ConvertFrom-Json | ConvertTo-Json -Depth 10 | Write-Host
```

---

## 🎯 Key Takeaways

| Issue | Fix |
|-------|-----|
| Backslash line continuation in PowerShell | Use backtick (`` ` ``) instead of backslash (`\`) |
| Wrong agent port | Use 8002 for research (not 8001) |
| Invalid API key | Generate fresh key using `/agents/buy` endpoint |
| JSON parsing errors | Quote JSON strings properly in PowerShell |

---

## PowerShell vs bash vs cmd

Different shells use different line continuation characters:

| Shell | Continuation Character | Example |
|-------|------------------------|---------|
| bash/Linux | `\` (backslash) | `command \` |
| PowerShell | `` ` `` (backtick) | `command \`` |
| cmd.exe | `^` (caret) | `command ^` |

---

## Recommended Approach

For the best experience on Windows:

1. **Use PowerShell** (built-in, modern) instead of cmd.exe
2. **Use `Invoke-WebRequest`** (PowerShell's native HTTP client) instead of curl
3. **Store complex JSON in variables** (easier to read and debug)
4. **Save API keys in environment variables** (for reuse across scripts)

---

## Save API Key in Environment Variable

```powershell
# After getting your API key
$env:MY_API_KEY = "sk-XnpuYd_WMrWRsK1vJxgVoN10C58BxTKoNTuSeNuY3Vw"

# Now use it in any command
$headers = @{
    "X-API-Key" = $env:MY_API_KEY
    "Content-Type" = "application/json"
}

Invoke-WebRequest -Uri "http://localhost:8002/run" `
    -Method POST `
    -Headers $headers `
    -Body '{"task":"Analyze trends"}'
```

---

## 🚀 Next Steps

1. **Register a user** - Use `/auth/register` endpoint
2. **Login** - Use `/auth/login` endpoint to get Bearer token
3. **Buy API Key** - Use `/agents/buy` with Bearer token
4. **Call Agent** - Use the API key with agent's `/run` endpoint

See `CURL_QUICK_REFERENCE.md` for complete examples.

---

## Status Summary

✅ **Authentication System: FULLY FUNCTIONAL**
✅ **API Key System: FULLY FUNCTIONAL**
✅ **All Agents: API Key Auth Enabled**
✅ **End-to-End Tests: PASSING**

---

Last Updated: April 17, 2026
