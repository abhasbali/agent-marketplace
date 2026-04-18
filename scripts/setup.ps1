# ============================================================
# Setup Script (Windows PowerShell)
# Creates virtual environment and installs dependencies
# Run from project root: powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
# ============================================================

$ErrorActionPreference = "Stop"

function Log-Info   { Write-Host "[$(Get-Date -Format 'HH:mm:ss')] $args" -ForegroundColor Cyan }
function Log-Success { Write-Host "[OK] $args" -ForegroundColor Green }
function Log-Warning { Write-Host "[WARN] $args" -ForegroundColor Yellow }
function Log-Error   { Write-Host "[ERROR] $args" -ForegroundColor Red }

Log-Info "AgentOS - Multi-Agent Platform Setup"
Log-Info "======================================"

$ROOT = Split-Path -Parent $PSScriptRoot
Set-Location $ROOT

# Step 1: Check Python
Log-Info "Checking Python installation..."
try {
    $pythonVersion = python --version 2>&1
    Log-Success "Python found: $pythonVersion"
} catch {
    Log-Error "Python not found. Please install Python 3.10+ from https://www.python.org/"
    exit 1
}

# Step 2: Check Node.js
Log-Info "Checking Node.js installation..."
try {
    $nodeVersion = node --version 2>&1
    Log-Success "Node.js found: $nodeVersion"
} catch {
    Log-Error "Node.js not found. Please install Node.js 18+ from https://nodejs.org/"
    exit 1
}

# Step 3: Create virtual environment
if (-not (Test-Path "venv")) {
    Log-Info "Creating Python virtual environment..."
    python -m venv venv
    Log-Success "Virtual environment created"
} else {
    Log-Success "Virtual environment already exists"
}

# Step 4: Activate venv and install dependencies
Log-Info "Activating virtual environment..."
& "venv\Scripts\Activate.ps1"

Log-Info "Installing Python dependencies..."
pip install -q -r requirements.txt
Log-Success "Python dependencies installed"

# Step 5: Create .env file
if (-not (Test-Path ".env")) {
    Log-Info "Creating .env file from template..."
    Copy-Item ".env.example" ".env"
    Log-Warning ".env file created. Please review and update with your settings:"
    Write-Host "   - JWT_SECRET_KEY (change in production!)"
    Write-Host "   - ADMIN_PASSWORD (change in production!)"
    Write-Host "   - LLM_PROVIDER (ollama, groq, openai, anthropic)"
    Write-Host "   - API keys for chosen LLM provider"
    Write-Host ""
} else {
    Log-Success ".env file already exists"
}

# Step 6: Install frontend dependencies
Set-Location "frontend"
Log-Info "Installing npm dependencies..."
npm install -q
Log-Success "npm dependencies installed"
Set-Location $ROOT

# Step 7: Summary
Write-Host ""
Log-Success "Setup complete!"
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Review and update .env file with your configuration"
Write-Host "2. Choose an LLM provider:"
Write-Host "   - Ollama (local): Download from https://ollama.ai"
Write-Host "   - Groq (free cloud): Get API key from https://console.groq.com/keys"
Write-Host "   - OpenAI: Get API key from https://platform.openai.com/"
Write-Host "   - Anthropic: Get API key from https://console.anthropic.com/"
Write-Host "3. Start the platform:"
Write-Host "   PowerShell: powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1"
Write-Host "   CMD: scripts/start-local.bat"
Write-Host ""

