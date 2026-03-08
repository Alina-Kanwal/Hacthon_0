@echo off
REM Create all required directories for Silver Tier

echo Creating Silver Tier directories...

cd /d "%~dp0"

if not exist "memory\Inbox" mkdir "memory\Inbox"
if not exist "memory\Watched_Folder" mkdir "memory\Watched_Folder"
if not exist "memory\Pending_Approval" mkdir "memory\Pending_Approval"
if not exist "memory\Approved" mkdir "memory\Approved"
if not exist "memory\Rejected" mkdir "memory\Rejected"
if not exist "memory\Done" mkdir "memory\Done"
if not exist "memory\Plans" mkdir "memory\Plans"
if not exist "memory\Schedules" mkdir "memory\Schedules"
if not exist "memory\Vault\Logs" mkdir "memory\Vault\Logs"
if not exist "memory\Vault\Briefings" mkdir "memory\Vault\Briefings"
if not exist "memory\Vault\Reports" mkdir "memory\Vault\Reports"

REM Create Rejected folder for failed approvals
if not exist "memory\Rejected" mkdir "memory\Rejected"

echo.
echo ✅ All directories created successfully!
echo.
echo Next steps:
echo 1. Run: python orchestrator\approval_executor.py
echo 2. In another terminal, test HITL flow (see HOW_TO_RUN.md)
echo.
pause
