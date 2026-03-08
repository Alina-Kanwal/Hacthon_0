@echo off
REM ==============================================================================
REM Gold Tier Preload and Run Script
REM ==============================================================================
REM This script:
REM 1. Checks if Ollama is running
REM 2. Preloads the llama3.2 model with force
REM 3. Keeps Ollama running in background
REM 4. Runs the orchestrator to process tasks
REM ==============================================================================

setlocal enabledelayedexpansion

echo ===============================================================================
echo Gold Tier AI Employee - Preload and Run
echo ===============================================================================
echo.

REM Check if Ollama is running
echo [1/5] Checking Ollama server...
curl -s http://localhost:11434/api/tags >nul 2>&1
if errorlevel 1 (
    echo ERROR: Ollama is not running!
    echo.
    echo Please start Ollama first:
    echo   ollama serve
    echo.
    echo Then run this script again.
    pause
    exit /b 1
)
echo OK: Ollama server is running
echo.

REM Check model availability
echo [2/5] Checking model availability...
curl -s http://localhost:11434/api/tags | findstr "llama3.2" >nul
if errorlevel 1 (
    echo WARNING: llama3.2 model not found!
    echo Pulling model now...
    ollama pull llama3.2
)
echo OK: Model llama3.2 is available
echo.

REM Preload model with force
echo [3/5] Preloading llama3.2 model...
echo This may take 30-90 seconds on first run...
echo.

REM Start ollama run in background and keep it running
start /B ollama run llama3.2 > ollama_preload.log 2>&1

REM Wait for model to load
echo Waiting for model to load...
timeout /t 60 /nobreak >nul

REM Check if preload was successful
findstr /C:"Hi" ollama_preload.log >nul
if errorlevel 1 (
    echo WARNING: Preload may not have completed
    echo Will proceed anyway with extended timeout...
) else (
    echo OK: Model preloaded successfully
)
echo.

REM Create test task if none exists
echo [4/5] Checking for tasks...
dir /B memory\Needs_Action\*.md >nul 2>&1
if errorlevel 1 (
    echo No tasks found. Creating test task...
    (
        echo # Test Task: Gold Tier Preload Validation
        echo.
        echo Please write "PRELOAD_FIXED" to memory/Done/preload_test.txt
        echo Then move this task to memory/Done/
    ) > memory\Needs_Action\test_preload.md
    echo Created: memory\Needs_Action\test_preload.md
) else (
    echo Found existing tasks in memory\Needs_Action\
)
echo.

REM Run orchestrator
echo [5/5] Running orchestrator...
echo.
python orchestrator\main_orchestrator.py --once

echo.
echo ===============================================================================
echo Orchestrator completed. Checking results...
echo ===============================================================================
echo.

timeout /t 3 /nobreak >nul

REM Check results
if exist memory\Done\preload_test.txt (
    echo ===============================================================================
    echo SUCCESS! Task completed!
    echo ===============================================================================
    echo.
    type memory\Done\preload_test.txt
    echo.
    echo Files in Done folder:
    dir /B memory\Done\
    echo.
) else (
    echo ===============================================================================
    echo Tasks may still be processing or failed
    echo ===============================================================================
    echo.
    echo Check Done folder:
    dir /B memory\Done\ 2>nul
    echo.
    echo Check logs:
    type memory\Logs\2026-03-07.json 2>nul ^| findstr "ralph_loop_complete ollama_error"
    echo.
)

echo ===============================================================================
echo Ollama is still running in background
echo To stop it, close the ollama run window or press Ctrl+C in its terminal
echo ===============================================================================
echo.

pause
