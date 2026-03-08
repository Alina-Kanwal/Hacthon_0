@echo off
echo ============================================
echo Gold Tier AI - Ollama Restart Script (Windows)
echo ============================================
echo.

echo [Step 1] Killing existing Ollama processes...
taskkill /F /IM ollama.exe >nul 2>&1
timeout /t 2 >nul

echo [Step 2] Starting Ollama server...
start "Ollama Server" cmd /k "ollama serve"

echo [Step 3] Waiting for Ollama to start (10 seconds)...
timeout /t 10

echo [Step 4] Testing Ollama connection...
curl -s http://localhost:11434/api/tags >nul 2>&1
if %errorlevel% equ 0 (
    echo [SUCCESS] Ollama is running!
    echo.
    echo [Step 5] Preloading llama3.2 model...
    echo Opening model in new window...
    start "Ollama Model" cmd /k "ollama run llama3.2"
    echo.
    echo ============================================
    echo Ollama restarted successfully!
    echo ============================================
    echo.
    echo Now you can run:
    echo   python orchestrator\main_orchestrator.py --once
    echo.
) else (
    echo [ERROR] Ollama failed to start
    echo Please check if Ollama is installed correctly
)

pause
