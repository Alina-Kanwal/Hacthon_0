@echo off
echo ============================================
echo Gold Tier AI - Orchestrator Test
echo ============================================
echo.

echo [1] Creating test task...
echo # Test Task: Hello World > memory\Needs_Action\hello_test.md
echo Please write "Hello from Gold Tier AI!" in memory\Done\hello_result.md and move this task to Done. >> memory\Needs_Action\hello_test.md

echo [2] Running orchestrator...
python orchestrator\main_orchestrator.py --once

echo.
echo [3] Checking results...
echo.
echo === Done Folder Contents ===
dir memory\Done\

echo.
echo === Test Result File ===
if exist memory\Done\hello_result.md (
    type memory\Done\hello_result.md
    echo.
    echo [SUCCESS] Task completed!
) else (
    echo [INFO] hello_result.md not found yet
)

echo.
if exist memory\Done\hello_test.md (
    echo [SUCCESS] Task moved to Done!
)

echo.
pause
