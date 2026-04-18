@echo off
REM ============================================================
REM Local Development Start Script (Windows Command Prompt)
REM Starts all services with hot-reload
REM Run from project root: cmd /c scripts/start-local.bat
REM ============================================================

setlocal enabledelayedexpansion

color 0A
cd /d "%~dp0.."

REM Load .env file if it exists
if exist .env (
    echo [INFO] .env file found
    for /f "delims==" %%A in (.env) do (
        for /f "tokens=1,* delims==" %%B in ("%%A=%%C") do (
            if not "%%B"=="" (
                set "%%B=%%C"
            )
        )
    )
    echo [SUCCESS] .env loaded
) else (
    if exist .env.example (
        copy .env.example .env
        echo [WARNING] Created .env from template - please edit secrets then rerun
        pause
        exit /b 1
    ) else (
        echo [ERROR] .env.example not found
        exit /b 1
    )
)

REM Check/create virtual environment
if not exist venv (
    echo [INFO] Creating virtual environment...
    python -m venv venv
    call venv\Scripts\activate.bat
    pip install -r requirements.txt -q
    echo [SUCCESS] Dependencies installed
) else (
    call venv\Scripts\activate.bat
)

REM Create log directory
if not exist "%TEMP%\agent-logs" mkdir "%TEMP%\agent-logs"

REM Start services
echo [INFO] Starting auth-service on port 8000...
start "auth-service" python -m uvicorn auth_service.main:app --host 0.0.0.0 --port 8000 --reload 1>"%TEMP%\agent-logs\auth-service.log" 2>&1
echo [SUCCESS] auth-service started
timeout /t 1 /nobreak

echo [INFO] Starting planner on port 8001...
start "planner" python -m uvicorn agents.planner.main:app --host 0.0.0.0 --port 8001 --reload 1>"%TEMP%\agent-logs\planner.log" 2>&1
echo [SUCCESS] planner started
timeout /t 1 /nobreak

echo [INFO] Starting research on port 8002...
start "research" python -m uvicorn agents.research.main:app --host 0.0.0.0 --port 8002 --reload 1>"%TEMP%\agent-logs\research.log" 2>&1
echo [SUCCESS] research started
timeout /t 1 /nobreak

echo [INFO] Starting code on port 8003...
start "code" python -m uvicorn agents.code.main:app --host 0.0.0.0 --port 8003 --reload 1>"%TEMP%\agent-logs\code.log" 2>&1
echo [SUCCESS] code started
timeout /t 1 /nobreak

echo [INFO] Starting data on port 8004...
start "data" python -m uvicorn agents.data.main:app --host 0.0.0.0 --port 8004 --reload 1>"%TEMP%\agent-logs\data.log" 2>&1
echo [SUCCESS] data started
timeout /t 1 /nobreak

echo [INFO] Starting execution on port 8005...
start "execution" python -m uvicorn agents.execution.main:app --host 0.0.0.0 --port 8005 --reload 1>"%TEMP%\agent-logs\execution.log" 2>&1
echo [SUCCESS] execution started
timeout /t 1 /nobreak

echo [INFO] Starting orchestrator on port 8010...
start "orchestrator" python -m uvicorn orchestrator.main:app --host 0.0.0.0 --port 8010 --reload 1>"%TEMP%\agent-logs\orchestrator.log" 2>&1
echo [SUCCESS] orchestrator started
timeout /t 1 /nobreak

REM Start frontend
echo [INFO] Starting React frontend...
cd frontend
if not exist node_modules (
    echo [INFO] Installing npm packages...
    call npm install -q
)
start "frontend" npm run dev 1>"%TEMP%\agent-logs\frontend.log" 2>&1
echo [SUCCESS] frontend started
cd ..

timeout /t 6 /nobreak

cls
echo.
echo ============================================================
echo   AgentOS Multi-Agent Platform - Running
echo ============================================================
echo.
echo   Frontend:       http://localhost:3000
echo   Auth Service:   http://localhost:8000/docs
echo   Planner:        http://localhost:8001/docs
echo   Research:       http://localhost:8002/docs
echo   Code:           http://localhost:8003/docs
echo   Data:           http://localhost:8004/docs
echo   Execution:      http://localhost:8005/docs
echo   Orchestrator:   http://localhost:8010/docs
echo.
echo   Default login:  admin / Admin@1234!
echo   Logs dir:       %TEMP%\agent-logs
echo.
echo   Run tests:      python scripts/test_integration.py
echo   Security audit: python scripts/security_check.py
echo.
echo   Close windows to stop all services
echo.

timeout /t 999999
