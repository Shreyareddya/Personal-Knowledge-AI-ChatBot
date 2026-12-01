Set-Location $PSScriptRoot

Write-Host "===================================================" -ForegroundColor Cyan
Write-Host "Starting Personal Knowledge AI (Frontend + Backend)" -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan

Write-Host "[1] Starting FastAPI Backend on port 8888..." -ForegroundColor Green
Start-Process -FilePath "cmd.exe" -ArgumentList "/k `".\.venv\Scripts\python.exe run.py`"" -Title "PK-AI Backend"

Write-Host "[2] Starting Vite Frontend on port 5173..." -ForegroundColor Green
Start-Process -FilePath "cmd.exe" -ArgumentList "/k `"cd web && npm run dev`"" -Title "PK-AI Frontend"

Write-Host "`nBoth services have been launched in separate windows!" -ForegroundColor Yellow
Write-Host "Make sure neither window is closed while you are using the app." -ForegroundColor White
