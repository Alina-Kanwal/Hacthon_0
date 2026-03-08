@echo off
REM ==============================================================================
REM Digital FTE – Approval Executor Launcher (Silver Tier)
REM ==============================================================================
REM
REM This script launches the Approval Executor that watches for approved
REM actions and executes them via MCP servers.
REM
REM The Approval Executor:
REM - Monitors memory/Approved/ for new approval folders
REM - Reads action_payload.json from each folder
REM - Executes the action via the appropriate MCP server
REM - Logs results to memory/Logs/YYYY-MM-DD.jsonl
REM - Moves processed folders to memory/Done/
REM
REM Usage:
REM   run-approval-executor.bat           # Start executor (polls every 30s)
REM   run-approval-executor.bat --once    # Process once and exit
REM   run-approval-executor.bat --fast    # Poll every 10 seconds
REM
REM ==============================================================================

echo.
echo ==============================================================================
echo Digital FTE – Approval Executor Launcher (Silver Tier)
echo ==============================================================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed
    pause
    exit /b 1
)

REM Check required packages
echo [1/3] Checking required packages...
python -c "import watchdog" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing watchdog package...
    pip install watchdog
) else (
    echo [OK] Required packages installed
)

REM Check Email MCP Server configuration
echo.
echo [2/3] Checking email configuration...
python mcp-servers\email-mcp\config.py >nul 2>&1
if errorlevel 1 (
    echo [WARNING] Email not configured
    echo.
    echo To enable email sending:
    echo   1. Copy .env.example to .env
    echo   2. Add your SMTP credentials:
    echo      SMTP_HOST=smtp.gmail.com
    echo      SMTP_PORT=587
    echo      SMTP_USER=your-email@gmail.com
    echo      SMTP_PASS=your-app-password
    echo.
    echo Press Ctrl+C to cancel or any key to continue without email...
    pause >nul
) else (
    echo [OK] Email configuration found
)

REM Create required directories
echo.
echo [3/3] Creating required folders...
if not exist "memory\Approved" mkdir "memory\Approved"
if not exist "memory\Pending_Approval" mkdir "memory\Pending_Approval"
if not exist "memory\Done" mkdir "memory\Done"
if not exist "memory\Logs" mkdir "memory\Logs"
echo [OK] Folders ready
echo.

REM Launch Approval Executor
echo ==============================================================================
echo Starting Approval Executor
echo ==============================================================================
echo.
echo Monitoring: memory\Approved\
echo Poll interval: 30 seconds
echo Log location: memory\Logs\YYYY-MM-DD.jsonl
echo.
echo Press Ctrl+C to stop
echo ==============================================================================
echo.

python orchestrator\approval_executor.py %*

echo.
echo ==============================================================================
echo Approval Executor stopped
echo ==============================================================================
echo.
echo Check memory\Logs\ for execution logs
echo Check memory\Done\ for completed actions
echo.
pause
