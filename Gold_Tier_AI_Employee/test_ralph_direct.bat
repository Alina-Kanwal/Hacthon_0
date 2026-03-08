@echo off
REM ============================================================================
REM Test Ralph Loop Direct - Timeout Fix Verification
REM ============================================================================

echo.
echo ============================================================
echo   Ralph Loop Direct Test - Timeout Fix
echo ============================================================
echo.

cd /d C:\Users\a\Desktop\quarter_4\hackthon_zero_final\Gold_Tier_AI_Employee

echo [1/3] Creating test task...
echo # Test: Direct Ralph Loop > memory\Needs_Action\ralph_test.md
echo Write 'RALPH_OK' to memory/Done/ralph_result.md >> memory\Needs_Action\ralph_test.md

echo ✅ Task created
echo.
echo [2/3] Running Ralph Loop (this will take 1-3 minutes)...
echo ============================================================

python ralph_loop.py --task "Write 'RALPH_OK' to memory/Done/ralph_result.md" --files memory\Needs_Action\ralph_test.md

echo.
echo ============================================================
echo [3/3] Checking results...
echo.

if exist memory\Done\ralph_result.md (
    echo ✅ SUCCESS: Result file created
    echo.
    type memory\Done\ralph_result.md
) else (
    echo ❌ FAIL: Result file NOT created
)

if exist memory\Done\ralph_test.md (
    echo ✅ SUCCESS: Task moved to Done
) else (
    echo ⚠️  Task still in Needs_Action
)

echo.
echo ============================================================
echo.
pause
