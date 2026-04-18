@echo off
REM ============================================================
REM Setup Script (Windows Command Prompt)
REM Creates virtual environment and installs dependencies
REM Run from project root: cmd /c scripts/setup.bat
REM ============================================================

setlocal enabledelayedexpansion
color 0A

cd /d "%~dp0.."

echo.
echo   AgentOS - Multi-Agent Platform Setup
echo   ======================================
echo.

REM Step 1: Check Python
echo [INFO] Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Please install Python 3.10+ from https://www.python.org/
    pause
    exit /b 1
)
for /f "tokens=*" %%i in ('python --version 2^>^&1') do set PYTHON_VER=%%i
echo [SUCCESS] %PYTHON_VER% found

REM Step 2: Check Node.js
echo [INFO] Checking Node.js installation...
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js not found. Please install Node.js 18+ from https://nodejs.org/
    pause
    exit /b 1
)
for /f "tokens=*" %%i in ('node --version') do set NODE_VER=%%i
echo [SUCCESS] Node.js %NODE_VER% found

REM Step 3: Create virtual environment
if not exist venv (
    echo [INFO] Creating Python virtual environment...
    python -m venv venv
    echo [SUCCESS] Virtual environment created
) else (
    echo [SUCCESS] Virtual environment already exists
)

REM Step 4: Activate venv and install dependencies
echo [INFO] Activating virtual environment...
call venv\Scripts\activate.bat

echo [INFO] Installing Python dependencies...
pip install -q -r requirements.txt
echo [SUCCESS] Python dependencies installed

REM Step 5: Create .env file
if not exist .env (
    echo [INFO] Creating .env file from template...
    copy .env.example .env
    echo [WARNING] .env file created. Please review and update with your settings:
    echo    - JWT_SECRET_KEY (change in production!)
    echo    - ADMIN_PASSWORD (change in production!)
    echo    - LLM_PROVIDER (ollama, groq, openai, anthropic)
    echo    - API keys for chosen LLM provider
    echo.
) else (
    echo [SUCCESS] .env file already exists
)

REM Step 6: Install frontend dependencies
cd frontend
echo [INFO] Installing npm dependencies...
call npm install -q
echo [SUCCESS] npm dependencies installed
cd ..

echo.
echo [SUCCESS] Setup complete!
echo.
echo Next steps:
echo 1. Review and update .env file with your configuration
echo 2. Choose an LLM provider:
echo    - Ollama (local): Download from https://ollama.ai
echo    - Groq (free cloud): Get API key from https://console.groq.com/keys
echo    - OpenAI: Get API key from https://platform.openai.com/
echo    - Anthropic: Get API key from https://console.anthropic.com/
echo 3. Start the platform:
echo    PowerShell: powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1
echo    CMD: scripts/start-local.bat
echo.

pause
