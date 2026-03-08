@echo off
REM ==============================================================================
REM Digital FTE – Verify Modular Watchers Setup
REM ==============================================================================

echo.
echo ==============================================================================
echo Digital FTE – Modular Watchers Verification
echo ==============================================================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found
    pause
    exit /b 1
)

REM Check watchdog
python -c "import watchdog" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] watchdog package not installed
    echo Installing now...
    pip install watchdog
)

echo [1/6] Checking watchers directory structure...
if exist "watchers\__init__.py" (
    echo [OK] watchers\__init__.py
) else (
    echo [MISSING] watchers\__init__.py
)

if exist "watchers\base_watcher.py" (
    echo [OK] watchers\base_watcher.py
) else (
    echo [MISSING] watchers\base_watcher.py
)

if exist "watchers\run_watchers.py" (
    echo [OK] watchers\run_watchers.py
) else (
    echo [MISSING] watchers\run_watchers.py
)

echo.
echo [2/6] Checking Gmail watcher...
if exist "watchers\watcher-01-gmail\gmail_watcher.py" (
    echo [OK] watchers\watcher-01-gmail\gmail_watcher.py
) else (
    echo [MISSING] watchers\watcher-01-gmail\gmail_watcher.py
)

echo.
echo [3/6] Checking Filesystem watcher...
if exist "watchers\watcher-02-filesystem\filesystem_watcher.py" (
    echo [OK] watchers\watcher-02-filesystem\filesystem_watcher.py
) else (
    echo [MISSING] watchers\watcher-02-filesystem\filesystem_watcher.py
)

echo.
echo [4/6] Checking memory folders...
if exist "memory\Inbox" (
    echo [OK] memory\Inbox\
) else (
    echo [MISSING] memory\Inbox\
)

if exist "memory\Watched_Folder" (
    echo [OK] memory\Watched_Folder\
) else (
    echo [MISSING] memory\Watched_Folder\
)

echo.
echo [5/6] Checking Bronze tier files...
if exist "watcher.py" (
    echo [OK] watcher.py (Bronze – unchanged)
) else (
    echo [MISSING] watcher.py
)

if exist "simple_brain.py" (
    echo [OK] simple_brain.py (Bronze – unchanged)
) else (
    echo [MISSING] simple_brain.py
)

echo.
echo [6/6] Listing available watchers...
python watchers\run_watchers.py --list

echo.
echo ==============================================================================
echo Verification Complete
echo ==============================================================================
echo.

echo To test the filesystem watcher:
echo   1. Run: run-watchers.bat --fs
echo   2. In another terminal: echo "Test" ^> memory\Watched_Folder\test.md
echo   3. Check: ls memory\Inbox\
echo.

pause
