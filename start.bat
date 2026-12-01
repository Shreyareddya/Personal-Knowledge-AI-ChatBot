@echo off
cd /d "%~dp0"
echo ===================================================
echo Starting Personal Knowledge AI (Frontend + Backend)
echo ===================================================

echo [1] Starting FastAPI Backend on port 8888...
start "PK-AI Backend" cmd /k ".\.venv\Scripts\python.exe run.py"

echo [2] Starting Vite Frontend on port 5173...
cd web
start "PK-AI Frontend" cmd /k "npm run dev"

echo.
echo Both services have been launched in separate windows!
echo Make sure neither window is closed while you are using the app.
