# Tropa - stop all services

$Root = $PSScriptRoot

Write-Host "Stopping Docker containers..." -ForegroundColor Yellow
Set-Location $Root
docker compose down

Write-Host "Stopping node processes..." -ForegroundColor Yellow
Get-Process -Name "node" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue

Write-Host "Done." -ForegroundColor Green
