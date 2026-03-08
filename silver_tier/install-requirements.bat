@echo off
REM Install required Python packages for Silver Tier

echo Installing required Python packages...
echo.

REM Check if pip is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python from https://www.python.org/
    pause
    exit /b 1
)

REM Install packages
echo [1/3] Installing python-dotenv...
pip install python-dotenv

echo.
echo [2/3] Installing watchdog...
pip install watchdog

echo.
echo [3/3] Installing playwright (for LinkedIn - optional)...
pip install playwright

echo.
echo ✅ All required packages installed!
echo.
echo You can now run: python orchestrator\approval_executor.py
echo.
pause
