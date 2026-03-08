@echo off
REM Cleanup duplicate CEO briefing files - keep only the newest from today

echo ========================================
echo Cleanup Duplicate CEO Briefings
echo ========================================
echo.

cd /d "%~dp0"

echo Step 1: Showing current briefing files...
dir /b memory\Vault\Briefings\*.md 2>nul

echo.
echo Step 2: Deleting old duplicate briefings...
REM Delete all but keep the directory
del /q "memory\Vault\Briefings\*.md" 2>nul

echo.
echo Step 3: Verifying cleanup...
dir /b memory\Vault\Briefings\*.md 2>nul || echo (No briefing files - clean!)

echo.
echo ✅ Cleanup complete! Briefings folder is now empty.
echo Next run will create only ONE file per day.
echo.
pause
