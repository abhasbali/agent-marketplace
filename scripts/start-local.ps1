# ============================================================
# Local Development Start Script (Windows PowerShell)
# Starts all services with hot-reload
# Run from project root: powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1
# ============================================================

param()

$ErrorActionPreference = "Stop"

function Log-Info   { Write-Host "[$(Get-Date -Format 'HH:mm:ss')] $args" -ForegroundColor Cyan }
function Log-Success { Write-Host "[OK] $args" -ForegroundColor Green }
function Log-Warning { Write-Host "[WARN] $args" -ForegroundColor Yellow }
function Log-Error   { Write-Host "[ERROR] $args" -ForegroundColor Red }

$ROOT = Split-Path -Parent $PSScriptRoot
Set-Location $ROOT

Log-Info "Starting AgentOS services..."

# Load .env file
if (Test-Path ".env") {
    Log-Success ".env file found"
    $envContent = Get-Content ".env" | Where-Object { $_ -notmatch '^\s*#' -and $_ -match '=' }
    foreach ($line in $envContent) {
        $parts = $line -split '=', 2
        if ($parts.Length -eq 2) {
            $name = $parts[0].Trim()
            $value = $parts[1].Trim()
            [Environment]::SetEnvironmentVariable($name, $value, "Process")
        }
    }
    Log-Success ".env loaded"
} else {
    Log-Error ".env file not found. Run setup first."
    exit 1
}

# Activate venv
if (-not (Test-Path "venv")) {
    Log-Error "Virtual environment not found. Run setup first."
    exit 1
}

Log-Info "Activating virtual environment..."
& "venv\Scripts\Activate.ps1"

# Create log directory
$logDir = "$env:TEMP\agent-logs"
if (-not (Test-Path $logDir)) {
    New-Item -ItemType Directory -Path $logDir | Out-Null
}

$SERVICES = @(
    @("auth-service",   "8000", "auth_service.main:app"),
    @("planner",        "8001", "agents.planner.main:app"),
    @("research",       "8002", "agents.research.main:app"),
    @("code",           "8003", "agents.code.main:app"),
    @("data",           "8004", "agents.data.main:app"),
    @("execution",      "8005", "agents.execution.main:app"),
    @("orchestrator",   "8010", "orchestrator.main:app")
)

$processes = @()

# Start all Python services
foreach ($svc in $SERVICES) {
    $name, $port, $module = $svc
    Log-Info "Starting $name on port $port..."
    $logFile = Join-Path $logDir "$name.log"
    
    $process = Start-Process -FilePath "python" `
        -ArgumentList "-m", "uvicorn", $module, "--host", "0.0.0.0", "--port", $port, "--reload" `
        -RedirectStandardOutput $logFile `
        -PassThru `
        -NoNewWindow
    
    $processes += $process
    Log-Success "$name started (PID $($process.Id))"
    Start-Sleep -Milliseconds 300
}

# Start frontend
Log-Info "Starting React frontend..."
$frontendPath = Join-Path $ROOT "frontend"
Set-Location $frontendPath

if (-not (Test-Path "node_modules")) {
    Log-Info "Installing npm packages..."
    cmd /c npm install -q
}

$frontendLogFile = Join-Path $logDir "frontend.log"
$frontendProcess = Start-Process -FilePath "cmd" `
    -ArgumentList "/c", "npm run dev" `
    -RedirectStandardOutput $frontendLogFile `
    -WorkingDirectory $frontendPath `
    -PassThru `
    -NoNewWindow

$processes += $frontendProcess
Log-Success "Frontend started (PID $($frontendProcess.Id))"

Set-Location $ROOT

Log-Info "Waiting 6 seconds for services to initialize..."
Start-Sleep -Seconds 6

Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "  AgentOS Multi-Agent Platform - Running" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
Write-Host ""
Write-Host "  Frontend:       http://localhost:3000" -ForegroundColor Cyan
Write-Host "  Auth Service:   http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "  Planner:        http://localhost:8001/docs" -ForegroundColor Cyan
Write-Host "  Research:       http://localhost:8002/docs" -ForegroundColor Cyan
Write-Host "  Code:           http://localhost:8003/docs" -ForegroundColor Cyan
Write-Host "  Data:           http://localhost:8004/docs" -ForegroundColor Cyan
Write-Host "  Execution:      http://localhost:8005/docs" -ForegroundColor Cyan
Write-Host "  Orchestrator:   http://localhost:8010/docs" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Default login:  admin / Admin@1234!" -ForegroundColor Yellow
Write-Host "  Logs dir:       $logDir" -ForegroundColor Yellow
Write-Host ""
Write-Host "  Press Ctrl+C to stop all services" -ForegroundColor Yellow
Write-Host ""

# Cleanup and wait
try {
    Wait-Process -InputObject $processes[0] -ErrorAction SilentlyContinue
} catch {
    Write-Host ""
}

