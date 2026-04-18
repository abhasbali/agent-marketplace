@echo off
REM AgentOS Client - Batch script for Windows
REM Usage: agent-call.bat planner "your task here"
REM Set SERVER_IP to your machine's IP address

setlocal enabledelayedexpansion

REM Configuration
set SERVER_IP=192.168.1.2
set PLANNER_PORT=8001
set RESEARCH_PORT=8002
set CODE_PORT=8003
set DATA_PORT=8004
set EXECUTION_PORT=8005
set ORCHESTRATOR_PORT=8010

REM Get arguments
if "%~1"=="" (
    echo Usage: agent-call.bat AGENT_NAME "TASK_DESCRIPTION"
    echo.
    echo Agents:
    echo   - planner
    echo   - research
    echo   - code
    echo   - data
    echo   - execution
    echo   - orchestrator
    echo.
    echo Examples:
    echo   agent-call.bat planner "plan my study schedule"
    echo   agent-call.bat research "what is machine learning"
    echo   agent-call.bat code "write a hello world in python"
    exit /b 1
)

set AGENT=%~1
set TASK=%~2

REM Determine port based on agent
if /i "%AGENT%"=="planner" (
    set PORT=!PLANNER_PORT!
) else if /i "%AGENT%"=="research" (
    set PORT=!RESEARCH_PORT!
) else if /i "%AGENT%"=="code" (
    set PORT=!CODE_PORT!
) else if /i "%AGENT%"=="data" (
    set PORT=!DATA_PORT!
) else if /i "%AGENT%"=="execution" (
    set PORT=!EXECUTION_PORT!
) else if /i "%AGENT%"=="orchestrator" (
    set PORT=!ORCHESTRATOR_PORT!
) else (
    echo Error: Unknown agent '%AGENT%'
    echo Available agents: planner, research, code, data, execution, orchestrator
    exit /b 1
)

set URL=http://%SERVER_IP%:%PORT%/run

echo [*] Calling %AGENT% agent at %URL%
echo [*] Task: %TASK%
echo.

REM Create JSON payload
for /f "delims=" %%A in ('powershell -Command "[ordered]@{task='%TASK%';context=[ordered]@{}} | ConvertTo-Json -Compress"') do set JSON=%%A

REM Call the endpoint
curl -X POST "%URL%" ^
  -H "Content-Type: application/json" ^
  -d "{\"task\":\"%TASK%\",\"context\":{}}"

echo.
echo [*] Done!
