@echo off
REM ============================================================================
REM Gold Tier AI Employee - Simple Start Script
REM Like Silver Tier: One command to start everything
REM ============================================================================

echo.
echo ============================================================
echo   Gold Tier AI Employee - Starting...
echo ============================================================
echo.

REM Step 1: Check if Ollama is running
echo [1/3] Checking Ollama...
curl -s http://localhost:11434/api/tags >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] Ollama is already running
) else (
    echo [START] Starting Ollama server...
    start "Ollama Server" /min ollama serve
    echo [WAIT] Waiting for Ollama to start (10 seconds)...
    timeout /t 10 >nul

    REM Verify Ollama started
    curl -s http://localhost:11434/api/tags >nul 2>&1
    if %errorlevel% equ 0 (
        echo [OK] Ollama started successfully
    ) else (
        echo [ERROR] Ollama failed to start
        echo Please install Ollama from https://ollama.com
        pause
        exit /b 1
    )
)

REM Step 2: Check if model is available
echo.
echo [2/3] Checking llama3.2 model...
curl -s http://localhost:11434/api/tags | findstr "llama3.2" >nul
if %errorlevel% equ 0 (
    echo [OK] Model llama3.2 found
) else (
    echo [WARN] Model llama3.2 not found
    echo [INFO] Will download on first use (this may take a few minutes)
)

REM Step 3: Run orchestrator
echo.
echo [3/3] Starting Gold Tier Orchestrator...
echo ============================================================
echo.

REM Check what user wants to do
if "%1"=="--once" (
    echo Running single cycle...
    python orchestrator\main_orchestrator.py --once
) else if "%1"=="--test" (
    echo Running test task...
    echo # Test Task: Simple Hello > memory\Needs_Action\auto_test.md
    echo Please write "Hello from Gold Tier!" to memory/Done/auto_test_result.md >> memory\Needs_Action\auto_test.md
    python orchestrator\main_orchestrator.py --once
    echo.
    echo Checking results...
    if exist memory\Done\auto_test.md (
        echo [SUCCESS] Task completed!
        type memory\Done\auto_test.md
    )
) else (
    echo Running continuous mode...
    echo Press Ctrl+C to stop
    echo.
    python orchestrator\main_orchestrator.py
)

echo.
echo ============================================================
echo.
pause
