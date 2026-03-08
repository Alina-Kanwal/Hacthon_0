@echo off
REM ==============================================================================
REM Digital FTE – Modular Watchers Launcher (Silver Tier)
REM ==============================================================================
REM
REM This script launches the new modular watcher system.
REM Multiple watchers can run in parallel, all writing to memory/Inbox/
REM
REM Watchers:
REM   - Gmail: Email polling via IMAP (requires configuration)
REM   - Filesystem: Monitor a folder for new files
REM
REM Usage:
REM   run-watchers.bat           # Start all enabled watchers
REM   run-watchers.bat --gmail   # Start only Gmail watcher
REM   run-watchers.bat --fs      # Start only filesystem watcher
REM   run-watchers.bat --list    # List available watchers
REM
REM Configuration:
REM   - Copy .env.example to .env
REM   - Set GMAIL_ENABLED=true or FILESYSTEM_ENABLED=true
REM   - For Gmail: Set IMAP_USER and IMAP_PASS
REM
REM ==============================================================================

echo.
echo ==============================================================================
echo Digital FTE – Modular Watchers Launcher (Silver Tier)
echo ==============================================================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed
    pause
    exit /b 1
)

REM Check watchdog package
python -c "import watchdog" >nul 2>&1
if errorlevel 1 (
    echo [1/2] Installing required package: watchdog
    pip install watchdog
) else (
    echo [1/2] Required packages installed
)

REM Create required directories
echo [2/2] Creating required folders...
if not exist "memory\Inbox" mkdir "memory\Inbox"
if not exist "memory\Watched_Folder" mkdir "memory\Watched_Folder"
if not exist "memory\Needs_Action" mkdir "memory\Needs_Action"
if not exist "memory\Done" mkdir "memory\Done"
if not exist "memory\Logs" mkdir "memory\Logs"
echo [OK] Folders ready
echo.

REM Launch watchers
echo ==============================================================================
echo Starting Modular Watchers
echo ==============================================================================
echo.
python watchers\run_watchers.py %*

echo.
echo ==============================================================================
echo Watchers stopped
echo ==============================================================================
echo.
echo Check memory\Inbox\ for processed items
echo.
pause
