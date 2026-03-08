@echo off
REM ==============================================================================
REM Digital FTE - Silver Tier Launcher
REM ==============================================================================
REM
REM Launches the complete Silver Tier Digital FTE system:
REM - Multi-channel file watcher (Inbox + WhatsApp)
REM - Advanced agent skills (classify, priority, reply, delegate)
REM - Real-time analytics and dashboard updates
REM - Debouncing to prevent duplicate processing
REM
REM Requirements:
REM - Python 3.8+ installed
REM - Ollama installed and running (for brain.py)
REM - Required Python packages: watchdog, openai
REM
REM Usage:
REM   run-silver.bat              - Start watcher with all features
REM   run-silver.bat brain         - Use full LLM brain (slower but smarter)
REM   run-silver.bat simple        - Use fast simple brain (default)
REM
REM ==============================================================================

echo.
echo ==============================================================================
echo Digital FTE - Silver Tier
echo ==============================================================================
echo.
echo Starting multi-channel watcher with advanced skills...
echo.

REM Check Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://www.python.org/
    pause
    exit /b 1
)

REM Check required packages
echo [1/4] Checking required packages...
python -c "import watchdog" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] watchdog package not found
    echo Installing: pip install watchdog
    pip install watchdog
)

python -c "import openai" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] openai package not found
    echo Installing: pip install openai
    pip install openai
)

echo [OK] All required packages installed
echo.

REM Check Ollama is running
echo [2/4] Checking Ollama service...
curl -s http://localhost:11434/api/tags >nul 2>&1
if errorlevel 1 (
    echo [WARNING] Ollama does not appear to be running
    echo.
    echo To start Ollama:
    echo   ollama serve
    echo.
    echo Press Ctrl+C to cancel, or any key to continue anyway...
    pause >nul
) else (
    echo [OK] Ollama is running
)
echo.

REM Create required directories
echo [3/4] Creating memory folders...
if not exist "memory\Inbox" mkdir "memory\Inbox"
if not exist "memory\WhatsApp_Inbox" mkdir "memory\WhatsApp_Inbox"
if not exist "memory\Needs_Action" mkdir "memory\Needs_Action"
if not exist "memory\Done" mkdir "memory\Done"
if not exist "memory\Logs" mkdir "memory\Logs"
if not exist "memory\skills" mkdir "memory\skills"
echo [OK] Memory folders ready
echo.

REM Check which brain to use
set BRAIN_TYPE=simple
if "%1"=="brain" set BRAIN_TYPE=brain

if "%BRAIN_TYPE%"=="simple" (
    echo [4/4] Starting watcher with simple_brain.py ^(fast, no LLM^)
    echo.
    echo Watching channels:
    echo   - memory\Inbox\
    echo   - memory\WhatsApp_Inbox\
    echo.
    echo Watcher is now running. Press Ctrl+C to stop.
    echo.
    python watcher.py
) else (
    echo [4/4] Starting watcher with brain.py ^(LLM-powered, slower^)
    echo.
    echo NOTE: brain.py requires Ollama with llama3.2 model
    echo.
    echo Watching channels:
    echo   - memory\Inbox\
    echo   - memory\WhatsApp_Inbox\
    echo.
    echo Watcher is now running. Press Ctrl+C to stop.
    echo.
    REM Temporarily switch watcher to use brain.py
    if exist watcher.py.bak del watcher.py.bak
    powershell -Command "(Get-Content watcher.py) -replace 'BRAIN_SCRIPT = Path\(\"simple_brain.py\"\)', 'BRAIN_SCRIPT = Path(\"brain.py\")' | Set-Content watcher.py.tmp"
    move watcher.py watcher.py.bak >nul
    move watcher.py.tmp watcher.py >nul
    python watcher.py
    move watcher.py.bak watcher.py >nul
)

echo.
echo ==============================================================================
echo Watcher stopped
echo ==============================================================================
echo.
echo Check your results:
echo   - Dashboard: memory\Dashboard.md
echo   - Analytics: memory\analytics.json
echo   - Logs: memory\Logs\
echo   - Actions: memory\Needs_Action\
echo.
pause
