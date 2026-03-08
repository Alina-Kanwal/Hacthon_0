"""
Gmail Watcher – watcher_01_gmail

Monitors Gmail inbox via IMAP and writes new emails to the unified Inbox.
Extracted from the original watcher.py GmailPoller class.

Features:
- IMAP email polling
- Unread email detection
- Unified Inbox format
- Configurable poll interval
"""

from .gmail_watcher import GmailWatcher

__all__ = ['GmailWatcher']
