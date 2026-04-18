@echo off
REM Quick API Key Setup Script for Windows
REM This script helps you quickly get an API key and test an agent

setlocal enabledelayedexpansion

REM Configuration
set AUTH_URL=http://localhost:8000
set DEFAULT_USERNAME=admin
set DEFAULT_PASSWORD=Admin@1234!

echo.
echo === AgentOS API Key Setup ===
echo.

REM Step 1: Login
echo Step 1: Logging in...
echo Username: %DEFAULT_USERNAME%
echo.

for /f "tokens=*" %%A in (
  'powershell -Command "
    $response = Invoke-WebRequest -Uri '%AUTH_URL%/auth/login' `
      -Method POST `
      -ContentType 'application/json' `
      -Body '{\"username\":\"%DEFAULT_USERNAME%\",\"password\":\"%DEFAULT_PASSWORD%\"}' `
      -UseBasicParsing
    $json = ConvertFrom-Json $response.Content
    Write-Host $json.access_token
  "') do set BEARER_TOKEN=%%A

if "!BEARER_TOKEN!"=="" (
    echo Failed to login.
    exit /b 1
)

echo Success! Logged in as %DEFAULT_USERNAME%
echo Token: %BEARER_TOKEN:~0,20%...
echo.

REM Step 2: List agents
echo Step 2: Available agents:
powershell -Command "
  $response = Invoke-WebRequest -Uri '%AUTH_URL%/agents/marketplace' -UseBasicParsing
  $json = ConvertFrom-Json $response.Content
  $json.agents | ForEach-Object { Write-Host ('  - ' + $_.name + ': ' + $_.description) }
"
echo.

REM Step 3: Choose agent
echo Step 3: Choose an agent to buy access for:
set /p AGENT_NAME="Enter agent name (code/research/data/planner/execution/orchestrator): "

REM Step 4: Buy agent
echo Step 4: Buying access to %AGENT_NAME% agent...

for /f "tokens=*" %%A in (
  'powershell -Command "
    $response = Invoke-WebRequest -Uri '%AUTH_URL%/agents/buy' `
      -Method POST `
      -ContentType 'application/json' `
      -Headers @{Authorization='Bearer %BEARER_TOKEN%'} `
      -Body '{\"agent_name\":\"%AGENT_NAME%\",\"expires_in_days\":90}' `
      -UseBasicParsing
    $json = ConvertFrom-Json $response.Content
    Write-Host $json.api_key
  "') do set API_KEY=%%A

if "!API_KEY!"=="" (
    echo Failed to buy agent.
    exit /b 1
)

echo Success! API key generated.
echo.
echo *** SAVE THIS KEY - You won't see it again! ***
echo API Key: %API_KEY%
echo.

REM Step 5: Get agent port
if "%AGENT_NAME%"=="planner" set PORT=8001
if "%AGENT_NAME%"=="research" set PORT=8002
if "%AGENT_NAME%"=="code" set PORT=8003
if "%AGENT_NAME%"=="data" set PORT=8004
if "%AGENT_NAME%"=="execution" set PORT=8005
if "%AGENT_NAME%"=="orchestrator" set PORT=8010

echo Step 5: Setting up environment variables...
set AGENT_URL=http://localhost:%PORT%
echo set AGENT_API_KEY=%API_KEY%
echo set AGENT_URL=%AGENT_URL%
echo.

REM Step 6: Test the agent
echo Step 6: Testing the agent...
echo Making a test request to %AGENT_NAME% agent...
echo.

if "%AGENT_NAME%"=="planner" set TEST_TASK=Plan a project to build a web application
if "%AGENT_NAME%"=="research" set TEST_TASK=Research the history of programming languages
if "%AGENT_NAME%"=="code" set TEST_TASK=Write a function to calculate factorial
if "%AGENT_NAME%"=="data" set TEST_TASK=Explain how to analyze sales data
if "%AGENT_NAME%"=="execution" set TEST_TASK=Describe steps to create a file with content
if "%AGENT_NAME%"=="orchestrator" set TEST_TASK=Build a Python web scraper for news articles

powershell -Command "
  $response = Invoke-WebRequest -Uri '%AGENT_URL%/run' `
    -Method POST `
    -ContentType 'application/json' `
    -Headers @{'X-API-Key'='%API_KEY%'} `
    -Body '{\"task\":\"%TEST_TASK%\",\"context\":{}}' `
    -UseBasicParsing
  
  $json = ConvertFrom-Json $response.Content
  if ($json.success -eq $true) {
    Write-Host 'SUCCESS! Agent responded successfully'
    Write-Host ''
    Write-Host 'Agent Card Name: ' $json.skill_card.name
    Write-Host 'Agent Description: ' $json.skill_card.description
  } else {
    Write-Host 'FAILED: ' $json.error
  }
"

echo.
echo === Setup Complete! ===
echo.
echo Quick Usage (in your terminal):
echo.
echo curl -X POST %AGENT_URL%/run ^
  -H "X-API-Key: %API_KEY%" ^
  -H "Content-Type: application/json" ^
  -d "{\"task\": \"Your task here\"}"
echo.

REM Step 7: Save to .env
set /p SAVE_ENV="Save API key to .env file? (y/n): "
if /i "%SAVE_ENV%"=="y" (
    echo.>> .env
    echo REM API Key for %AGENT_NAME% agent = expires in 90 days>> .env
    echo set AGENT_API_KEY=%API_KEY%>> .env
    echo set AGENT_NAME=%AGENT_NAME%>> .env
    echo set AGENT_URL=%AGENT_URL%>> .env
    echo set AGENT_PORT=%PORT%>> .env
    echo Saved to .env
)

echo.
echo All done! Your API key is ready to use.
echo.

pause
