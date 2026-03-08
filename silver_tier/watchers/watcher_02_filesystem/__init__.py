"""
Filesystem Watcher – watcher_02_filesystem

Monitors a specified folder for new files and writes them to the unified Inbox.

Features:
- Real-time file system monitoring
- Configurable file patterns (.txt, .md, .pdf, etc.)
- Recursive or non-recursive watching
- Preserves original file content
- Adds metadata about source file
"""

from .filesystem_watcher import FilesystemWatcher

__all__ = ['FilesystemWatcher']
