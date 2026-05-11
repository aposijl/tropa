# Tropa - start all services
# Run from project root: .\start.ps1

$Root = $PSScriptRoot

Write-Host "=== Tropa Startup ===" -ForegroundColor Cyan

# 1. Check Docker
$dockerRunning = $false
try {
    docker info 2>$null | Out-Null
    $dockerRunning = $LASTEXITCODE -eq 0
} catch {}

if (-not $dockerRunning) {
    Write-Host "Starting Docker Desktop..." -ForegroundColor Yellow
    Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"
    Write-Host "Waiting for Docker (up to 60 sec)..." -ForegroundColor Yellow
    $elapsed = 0
    while ($elapsed -lt 60) {
        Start-Sleep -Seconds 3
        $elapsed += 3
        docker info 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { break }
        Write-Host "  ${elapsed}s..." -ForegroundColor DarkGray
    }
}

Write-Host "Docker ready." -ForegroundColor Green

# 2. PostgreSQL + Redis
Write-Host "Starting PostgreSQL + Redis..." -ForegroundColor Yellow
Set-Location $Root
docker compose up -d
Write-Host "Database ready." -ForegroundColor Green

# 3. Backend
Write-Host "Starting Backend..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\backend'; Write-Host 'Backend: http://localhost:8001' -ForegroundColor Cyan; uvicorn main:app --reload --port 8001"

# 4. Frontend
Write-Host "Starting Frontend..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\frontend'; Write-Host 'Frontend: http://localhost:3000' -ForegroundColor Cyan; npm start"

Write-Host ""
Write-Host "=== All services started ===" -ForegroundColor Green
Write-Host "  Frontend  -> http://localhost:3000"
Write-Host "  Backend   -> http://localhost:8001"
Write-Host "  API docs  -> http://localhost:8001/docs"
Write-Host ""
Write-Host "To stop: run .\stop.ps1" -ForegroundColor DarkGray
