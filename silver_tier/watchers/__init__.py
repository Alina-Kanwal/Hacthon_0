"""
Digital FTE – Modular Watchers System (Silver Tier)

A modular, extensible watcher system that monitors multiple input channels
and writes all tasks to a unified Inbox format.

Watchers:
- watcher-01-gmail: Email polling via IMAP
- watcher-02-filesystem: File system monitoring
- watcher-03-whatsapp: WhatsApp messages (future)
- watcher-04-linkedin: LinkedIn messages (future)

All watchers write to memory/Inbox/ in a unified format for processing
by simple_brain.py and brain.py.
"""

__version__ = "1.0.0"
__author__ = "Digital FTE"

from .base_watcher import BaseWatcher
from .run_watchers import WatcherLauncher

__all__ = ['BaseWatcher', 'WatcherLauncher']
