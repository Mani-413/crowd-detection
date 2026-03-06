# SentinelAI - Start All Services
Write-Host "Starting SentinelAI..." -ForegroundColor Cyan

# Kill any existing instances
Write-Host "Clearing existing processes..." -ForegroundColor Yellow
taskkill /F /IM node.exe /T 2>$null
taskkill /F /IM python.exe /T 2>$null

Start-Sleep -Seconds 1

# Start Backend
Write-Host "Starting Backend on port 9000..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\MANIKANDAN\crowd detection\backend'; python -m uvicorn main:app --host 0.0.0.0 --port 9000"

Start-Sleep -Seconds 2

# Start Frontend
Write-Host "Starting Frontend on port 9001..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:\Users\MANIKANDAN\crowd detection\frontend'; npm run dev -- --port 9001 --host"

Write-Host ""
Write-Host "--------------------------------------------" -ForegroundColor Cyan
Write-Host " SentinelAI is starting up!" -ForegroundColor Cyan
Write-Host " Frontend: http://localhost:9001" -ForegroundColor White
Write-Host " Backend:  http://localhost:9000" -ForegroundColor White
Write-Host "--------------------------------------------" -ForegroundColor Cyan
