#!/usr/bin/env python3
"""
Base Watcher Class – Silver Tier

Abstract base class for all watchers. Provides:
- Unified Inbox writing format
- Logging infrastructure
- Lifecycle management (start, stop, is_running)
- Helper methods for file operations

All watchers must inherit from BaseWatcher and implement:
- watch() method: Main monitoring loop
- cleanup() method: Resource cleanup on shutdown
"""

import os
import sys
import time
import threading
from pathlib import Path
from datetime import datetime
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

# Fix Windows encoding (only if stdout has buffer attribute)
if sys.platform == 'win32':
    import codecs
    if hasattr(sys.stdout, 'buffer'):
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    if hasattr(sys.stderr, 'buffer'):
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')


class BaseWatcher(ABC):
    """
    Abstract base class for all watchers.

    All watchers must:
    1. Inherit from BaseWatcher
    2. Implement watch() method
    3. Implement cleanup() method
    4. Call super().__init__() with config
    5. Write to Inbox using write_to_inbox()
    """

    # Unified Inbox directory (all watchers write here)
    INBOX_DIR = Path("memory/Inbox")

    def __init__(self, name: str, config: Dict[str, Any]):
        """
        Initialize the watcher.

        Args:
            name: Watcher name (e.g., "gmail", "filesystem")
            config: Watcher configuration dictionary
        """
        self.name = name
        self.config = config
        self.is_running = False
        self._thread = None
        self._lock = threading.Lock()

        # Ensure Inbox directory exists
        self.INBOX_DIR.mkdir(parents=True, exist_ok=True)

        self.log(f"🔧 Initialized: {self.name} watcher")

    @abstractmethod
    def watch(self):
        """
        Main monitoring loop.

        This method should:
        1. Check is_running flag in loop
        2. Monitor the input source (email, files, API, etc.)
        3. Call write_to_inbox() for each new item
        4. Sleep appropriately to avoid CPU spin

        Example:
            while self.is_running:
                items = self.fetch_new_items()
                for item in items:
                    self.write_to_inbox(item)
                time.sleep(poll_interval)
        """
        pass

    @abstractmethod
    def cleanup(self):
        """
        Cleanup resources on shutdown.

        This method should:
        1. Close network connections
        2. Release file handles
        3. Flush any buffers
        4. Save state if needed

        Called automatically when watcher is stopped.
        """
        pass

    def start(self) -> threading.Thread:
        """
        Start the watcher in a background thread.

        Returns:
            The thread object running this watcher
        """
        if self.is_running:
            self.log(f"⚠️ {self.name} watcher already running")
            return self._thread

        self.is_running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name=f"{self.name}-watcher")
        self._thread.start()
        self.log(f"▶️ {self.name} watcher started in background thread")
        return self._thread

    def stop(self):
        """Stop the watcher gracefully."""
        if not self.is_running:
            return

        self.log(f"🛑 Stopping {self.name} watcher...")
        self.is_running = False

        # Give thread time to exit gracefully
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)

        # Call cleanup
        try:
            self.cleanup()
        except Exception as e:
            self.log(f"⚠️ Error during cleanup: {e}")

        self.log(f"✅ {self.name} watcher stopped")

    def _run_loop(self):
        """Internal method that runs the watch() loop."""
        try:
            self.watch()
        except Exception as e:
            self.log(f"❌ Error in {self.name} watcher loop: {e}")
            import traceback
            self.log(f"📋 Traceback:\n{traceback.format_exc()}")
        finally:
            self.is_running = False

    def write_to_inbox(self, content: str, metadata: Dict[str, Any]) -> Optional[Path]:
        """
        Write a task to the unified Inbox.

        All watchers must use this method to write to Inbox.
        Ensures consistent format for simple_brain.py processing.

        Args:
            content: The main content (email body, message, etc.)
            metadata: Dictionary with keys:
                - source: Source name (e.g., "gmail", "filesystem", "whatsapp")
                - type: Item type (e.g., "email", "message", "task", "document")
                - from: Sender/source identifier (optional)
                - subject: Title/subject (optional)
                - timestamp: ISO timestamp (optional, auto-generated if omitted)
                - raw_data: Raw/original data (optional, for reference)

        Returns:
            Path to the created file, or None if failed
        """
        try:
            # Generate timestamp if not provided
            if 'timestamp' not in metadata:
                metadata['timestamp'] = datetime.now().isoformat()

            # Create unique filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            source = metadata.get('source', self.name).lower()
            item_type = metadata.get('type', 'item').lower()
            subject_slug = self._slugify(metadata.get('subject', 'untitled'))
            filename = f"{source}_{item_type}_{timestamp}_{subject_slug}.md"

            # Build full content with metadata header
            full_content = self._build_inbox_content(content, metadata)

            # Write to Inbox
            filepath = self.INBOX_DIR / filename
            filepath.write_text(full_content, encoding='utf-8')

            self.log(f"📥 Wrote to Inbox: {filename}")
            return filepath

        except Exception as e:
            self.log(f"❌ Failed to write to Inbox: {e}")
            return None

    def _build_inbox_content(self, content: str, metadata: Dict[str, Any]) -> str:
        """
        Build the unified Inbox format with metadata header.

        Format:
        ```markdown
        ---
        source: gmail
        type: email
        from: sender@example.com
        subject: Email Subject
        timestamp: 2026-03-03T12:34:56
        ---

        # Email Subject

        Email body content here...
        ```
        """
        header = "---\n"
        for key, value in metadata.items():
            if value is not None:
                header += f"{key}: {value}\n"
        header += "---\n\n"

        # Add title if subject provided
        if metadata.get('subject'):
            header += f"# {metadata['subject']}\n\n"

        return header + content

    def _slugify(self, text: str) -> str:
        """Convert text to filesystem-safe slug."""
        import re
        # Remove special chars, replace spaces with underscores
        slug = re.sub(r'[^\w\s-]', '', text.lower())
        slug = re.sub(r'[-\s]+', '_', slug)
        # Limit length
        return slug[:50]

    def log(self, message: str):
        """Log a message with timestamp and watcher name."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_message = f"[{timestamp}] [{self.name.upper()}] {message}"
        print(log_message)

    @property
    def running(self) -> bool:
        """Check if watcher is currently running."""
        return self.is_running
