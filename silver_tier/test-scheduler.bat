@echo off
REM Scheduler Test Script
REM This will verify that the scheduler is working correctly

echo ========================================
echo Scheduler Test - Silver Tier
echo ========================================
echo.

cd /d "%~dp0"

echo Step 1: Verify .env settings...
findstr /C:"SCHEDULE_INTERVAL_MINUTES=1" .env >nul
if errorlevel 1 (
    echo ❌ ERROR: SCHEDULE_INTERVAL_MINUTES not set to 1 in .env
    echo Please edit .env and set: SCHEDULE_INTERVAL_MINUTES=1
    pause
    exit /b 1
)
echo ✓ SCHEDULE_INTERVAL_MINUTES=1 found in .env

echo.
echo Step 2: Check Vault/Logs directory...
if not exist "memory\Vault\Logs" (
    echo Creating memory\Vault\Logs...
    mkdir "memory\Vault\Logs"
)
echo ✓ Vault/Logs directory exists

echo.
echo Step 3: Create test schedule...
(
echo {
echo   "schedule_id": "test_immediate",
echo   "name": "Immediate Test",
echo   "description": "Test scheduler - runs every 1 minute",
echo   "schedule_type": "interval",
echo   "interval_minutes": 1,
echo   "enabled": true,
echo   "task_type": "daily_vault_scan",
echo   "parameters": {}
echo }
) > memory\Schedules\test_immediate.json
echo ✓ Test schedule created: memory\Schedules\test_immediate.json

echo.
echo Step 4: Check current state...
echo Files in Vault\Logs:
dir /b memory\Vault\Logs\ 2>nul | findstr /i "." || echo (empty)

echo.
echo ========================================
echo READY TO TEST!
echo ========================================
echo.
echo Instructions:
echo 1. Start approval executor in a terminal:
echo    python orchestrator\approval_executor.py
echo.
echo 2. Watch for these log messages:
echo    - "SCHEDULE_INTERVAL_MINUTES env = 1"
echo    - "Checking schedules..."
echo    - "Executing test_immediate"
echo    - "Created marker: schedule_test_*.txt"
echo.
echo 3. After 1 minute, check memory\Vault\Logs\ for:
echo    - YYYY-MM-DD.jsonl (audit log)
echo    - schedule_test_*.txt (test marker)
echo.
echo 4. To check logs in real-time, run in another terminal:
echo    dir memory\Vault\Logs\ /o:d
echo.
pause
