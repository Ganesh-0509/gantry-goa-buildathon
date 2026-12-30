@echo off
echo ====================================
echo   AgentGuard Test Suite
echo ====================================
echo.

cd backend

echo [1/3] Running backend unit tests...
pytest -v --tb=short

echo.
echo [2/3] Running test coverage...
pytest --cov=. --cov-report=term-missing

echo.
echo [3/3] Running system integration test...
cd ..
python test-system.py

echo.
echo ====================================
echo   Test suite complete!
echo ====================================
pause
