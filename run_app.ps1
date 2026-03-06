# SentinelAI Unified Startup Script
Write-Host "🚀 Starting SentinelAI Ecosystem..." -ForegroundColor Cyan

# 1. Kill existing processes to avoid port conflicts
Write-Host "🧹 Cleaning up existing processes..." -ForegroundColor Yellow
Get-Process | Where-Object { $_.ProcessName -match "python|node|uvicorn" } | Stop-Process -Force -ErrorAction SilentlyContinue

Start-Sleep -Seconds 1

# 2. Start Backend
Write-Host "🌐 Starting Backend (FastAPI) on http://localhost:9000..." -ForegroundColor Green
$backendCmd = "cd 'c:\Users\MANIKANDAN\crowd detection\backend'; ..\.venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 9000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "$backendCmd"

Start-Sleep -Seconds 3

# 3. Start Frontend
Write-Host "💻 Starting Frontend (Vite) on http://localhost:5173..." -ForegroundColor Green
$frontendCmd = "cd 'c:\Users\MANIKANDAN\crowd detection\frontend'; npm run dev -- --port 5173 --host"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "$frontendCmd"

Write-Host "`n✅ SentinelAI is now launching!" -ForegroundColor Cyan
Write-Host "--------------------------------------------"
Write-Host " 🔗 Backend API: http://localhost:9000" -ForegroundColor White
Write-Host " 🔗 Frontend UI:  http://localhost:5173" -ForegroundColor White
Write-Host "--------------------------------------------"
Write-Host "🚀 Opening Dashboard..." -ForegroundColor Gray
Start-Process "http://localhost:5173"
Write-Host "Please wait a few seconds for servers to initialize." -ForegroundColor Gray
