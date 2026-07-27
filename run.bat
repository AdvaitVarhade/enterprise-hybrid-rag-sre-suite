@echo off
title RAG System Launcher
echo ===================================================
echo           Starting Complete RAG System             
echo ===================================================
echo.

:: 1. Start FastAPI Backend Server
echo [1/3] Starting FastAPI Backend (Port 8000)...
start "RAG Backend Server" cmd /k "python -u src/api.py"

:: Give the backend a few seconds to load models into memory
echo Waiting for backend models to load...
timeout /t 6 /nobreak >nul

:: 2. Start Next.js Frontend
echo [2/3] Starting Next.js Chat UI (Port 3000)...
start "RAG Frontend UI" cmd /k "cd frontend && npm run dev"

:: 3. Start Streamlit Observability Dashboard
echo [3/3] Starting Streamlit SRE Dashboard (Port 8501)...
start "RAG SRE Dashboard" cmd /k "python -m streamlit run dashboard/app.py --server.port 8501"

echo.
echo ===================================================
echo All services successfully launched!
echo.
echo  - Chat UI:     http://localhost:3000
echo  - API Backend: http://127.0.0.1:8000
echo  - Dashboard:   http://localhost:8501
echo.
echo Close the individual command windows to stop services.
echo ===================================================
echo.
pause
