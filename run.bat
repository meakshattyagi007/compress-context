@echo off
title ContextCompress Server
echo =========================================================
echo  ContextCompress // High-Performance Context Minimizer
echo =========================================================
echo.

:: Check if virtual environment exists
if not exist ".venv\Scripts\activate.bat" (
    echo [ERROR] Virtual environment not found in .venv
    echo Please ensure dependencies are installed.
    pause
    exit /b 1
)

echo [INFO] Activating virtual environment...
call .venv\Scripts\activate.bat

echo [INFO] Launching Uvicorn server on http://127.0.0.1:8000...
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

if %errorlevel% neq 0 (
    echo [ERROR] Server terminated unexpectedly.
    pause
)
