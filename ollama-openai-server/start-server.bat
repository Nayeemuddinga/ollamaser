@echo off
REM start-server.bat
echo 🚀 Starting Private OpenAI Server...
echo.

REM Set environment
set OLLAMA_HOST=0.0.0.0:11434

REM Start Ollama in background (if not running)
tasklist /FI "IMAGENAME eq ollama.exe" | find "ollama.exe" >nul
if %ERRORLEVEL% NEQ 0 (
    echo ⏳ Starting Ollama...
    start /B ollama serve
    timeout /t 5 /nobreak >nul
)

REM Activate venv if exists
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

REM Start FastAPI server
echo 🌐 Server running at:
echo   • Local: http://localhost:8000
echo   • LAN:   http://%COMPUTERNAME%.local:8000
echo   • Docs:  http://localhost:8000/docs
echo.
echo 🔑 API Keys: %API_KEYS%
echo.
echo Press Ctrl+C to stop.
echo.

uvicorn main:app --host 0.0.0.0 --port 8000 --log-level info

start-server.bat