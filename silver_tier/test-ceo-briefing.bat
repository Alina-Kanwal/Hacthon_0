@echo off
REM CEO Briefing Test Script

echo ========================================
echo CEO Briefing Test - Silver Tier
echo ========================================
echo.

cd /d "%~dp0"

echo Step 1: Verify .env has DEV_MODE=true
findstr /C:"DEV_MODE=true" .env >nul
if errorlevel 1 (
    echo ❌ ERROR: DEV_MODE not set to true in .env
    echo CEO briefing requires DEV_MODE=true for testing on non-Monday days
    pause
    exit /b 1
)
echo ✓ DEV_MODE=true found

echo.
echo Step 2: Verify morning_ceo_briefing schedule is enabled
findstr /C:"\"enabled\": true" memory\Schedules\morning_ceo_briefing.json >nul
if errorlevel 1 (
    echo ❌ ERROR: morning_ceo_briefing.json is not enabled
    pause
    exit /b 1
)
echo ✓ Schedule is enabled

echo.
echo Step 3: Check Briefings folder exists
if not exist "memory\Vault\Briefings" (
    mkdir "memory\Vault\Briefings"
    echo Created memory\Vault\Briefings
)
echo ✓ Briefings folder ready

echo.
echo ========================================
echo READY TO TEST CEO BRIEFING!
echo ========================================
echo.
echo Instructions:
echo 1. Start approval executor:
echo    python orchestrator\approval_executor.py
echo.
echo 2. Watch for these log messages:
echo    - "Checking morning_ceo_briefing: enabled=True"
echo    - "Executing morning_ceo_briefing"
echo    - "Created briefing: YYYY-WXX-HHMMSS-CEO-Briefing.md"
echo.
echo 3. Check memory\Vault\Briefings\ for the briefing file
echo.
echo 4. View the briefing:
echo    type memory\Vault\Briefings\*.md
echo.
echo Expected file name format:
echo    YYYY-WXX-HHMMSS-CEO-Briefing.md
echo    Example: 2026-W10-20260304_120000-CEO-Briefing.md
echo.
pause
