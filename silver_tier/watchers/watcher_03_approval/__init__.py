"""
Approval Watcher – watcher_03_approval

Monitors the Approved/ folder for human-approved actions and creates
signal files in Inbox/ to trigger execution.

This watcher enables the Human-in-the-Loop (HITL) workflow:
1. Claude creates approval requests in Pending_Approval/
2. Human reviews and moves approved actions to Approved/
3. This watcher detects approved actions and signals Claude to execute
"""

from .approval_watcher import ApprovalWatcher

__all__ = ['ApprovalWatcher']
