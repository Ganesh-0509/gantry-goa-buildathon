@echo off
echo ====================================
echo   AgentGuard - Full Stack Launcher
echo ====================================
echo.
echo Starting Backend on http://localhost:8000
start cmd /k "cd backend && python -m uvicorn main:app --reload"
timeout /t 3 /nobreak >nul
echo.
echo Starting Frontend on http://localhost:5173
start cmd /k "cd frontend && npm run dev"
echo.
echo ====================================
echo   Both services starting...
echo   Backend: http://localhost:8000
echo   Frontend: http://localhost:5173
echo   API Docs: http://localhost:8000/docs
echo ====================================
echo.
echo Press any key to exit (services will keep running)
pause >nul
