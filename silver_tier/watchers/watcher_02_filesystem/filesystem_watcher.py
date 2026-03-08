#!/usr/bin/env python3
"""
Filesystem Watcher – watcher-02-filesystem

Monitors a specified folder for new files and writes them to the unified Inbox.

This is a NEW Silver Tier feature - demonstrates modular watcher architecture.
"""

import os
import sys
import time
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, Set, List

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler, FileCreatedEvent
except ImportError:
    print("⚠️ 'watchdog' package not installed")
    print("   Install: pip install watchdog")
    sys.exit(1)

# Add parent directory to path to import base_watcher
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from base_watcher import BaseWatcher


class FilesystemWatcher(BaseWatcher, FileSystemEventHandler):
    """
    Filesystem Watcher - monitors a folder for new files.

    Config:
        - watch_path: Path to folder to watch (required)
        - file_patterns: List of file patterns to match (default: ['*.md', '*.txt'])
        - recursive: Watch subdirectories (default: False)
        - exclude_patterns: List of patterns to exclude (default: ['.tmp', '.temp', '~'])
        - move_after: Move original file to Done after processing (default: False)

    Example:
        Watches memory/Watched_Folder/ for new .md and .txt files.
        When a new file appears, it reads the content and writes to
        memory/Inbox/ with metadata about the source file.
    """

    def __init__(self, config: Dict[str, Any]):
        BaseWatcher.__init__(self, "filesystem", config)

        # Watch configuration
        self.watch_path = Path(config.get('watch_path', 'memory/Watched_Folder'))
        self.file_patterns = config.get('file_patterns', ['*.md', '*.txt'])
        self.recursive = config.get('recursive', False)
        self.exclude_patterns = config.get('exclude_patterns', ['.tmp', '.temp', '~', '.swp', '.lock'])
        self.move_after = config.get('move_after', False)

        # Track processed files to avoid duplicates
        self.processed_files: Set[str] = set()

        # Watchdog observer
        self.observer = None

        # Ensure watch path exists
        self.watch_path.mkdir(parents=True, exist_ok=True)

        self.log(f"📁 Watching: {self.watch_path}")
        self.log(f"   Patterns: {', '.join(self.file_patterns)}")
        self.log(f"   Recursive: {self.recursive}")
        self.log(f"   Move after: {self.move_after}")

    def watch(self):
        """Main monitoring loop - uses watchdog to watch for file creation events."""
        # Start watchdog observer
        self.observer = Observer()
        self.observer.schedule(self, str(self.watch_path), recursive=self.recursive)
        self.observer.start()

        self.log(f"👀 Filesystem watcher started")

        # Keep thread alive
        while self.is_running:
            time.sleep(1)

    def cleanup(self):
        """Stop the watchdog observer."""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self.log(f"📁 Filesystem watcher stopped")

    def on_created(self, event):
        """
        Handle file creation events.

        Called by watchdog when a new file is created in the watched folder.
        """
        # Skip directories
        if event.is_directory:
            return

        filepath = Path(event.src_path)
        filename = filepath.name

        # Check if file matches pattern
        if not self._matches_pattern(filename):
            return

        # Check if should be excluded
        if self._should_exclude(filename):
            return

        # Check if already processed
        file_hash = self._get_file_hash(filepath)
        if file_hash in self.processed_files:
            return

        self.log(f"📄 New file detected: {filename}")

        # Small delay to ensure file is fully written
        time.sleep(0.5)

        # Read file content
        try:
            content = filepath.read_text(encoding='utf-8')
        except Exception as e:
            self.log(f"⚠️ Could not read file {filename}: {e}")
            return

        # Determine content type
        content_type = self._get_content_type(filepath)

        # Write to unified Inbox
        inbox_path = self.write_to_inbox(
            content=content,
            metadata={
                'source': 'filesystem',
                'type': content_type,
                'from': str(filepath.parent),
                'subject': filename,
                'timestamp': datetime.now().isoformat(),
                'raw_data': f"Source path: {filepath}"
            }
        )

        if inbox_path:
            # Mark as processed
            self.processed_files.add(file_hash)

            # Move to Done if configured
            if self.move_after:
                self._move_to_done(filepath)

    def _matches_pattern(self, filename: str) -> bool:
        """Check if filename matches any of the configured patterns."""
        for pattern in self.file_patterns:
            if filename.endswith(pattern.replace('*', '')):
                return True
        return False

    def _should_exclude(self, filename: str) -> bool:
        """Check if filename should be excluded."""
        for pattern in self.exclude_patterns:
            if pattern in filename or filename.endswith(pattern):
                return True
        return False

    def _get_file_hash(self, filepath: Path) -> str:
        """Calculate MD5 hash of file for duplicate detection."""
        try:
            content = filepath.read_bytes()
            return hashlib.md5(content).hexdigest()
        except Exception:
            return ""

    def _get_content_type(self, filepath: Path) -> str:
        """Determine content type based on file extension."""
        suffix = filepath.suffix.lower()

        type_map = {
            '.md': 'markdown',
            '.txt': 'text',
            '.pdf': 'pdf',
            '.doc': 'document',
            '.docx': 'document',
            '.csv': 'data',
            '.json': 'data',
            '.xml': 'data',
        }

        return type_map.get(suffix, 'file')

    def _move_to_done(self, filepath: Path):
        """Move processed file to Done directory."""
        try:
            done_dir = Path("memory/Done")
            done_dir.mkdir(parents=True, exist_ok=True)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            new_name = f"{timestamp}_{filepath.name}"
            new_path = done_dir / new_name

            filepath.rename(new_path)
            self.log(f"📦 Moved to Done: {new_name}")

        except Exception as e:
            self.log(f"⚠️ Could not move file to Done: {e}")


# ============================================================================
# FOR TESTING: Run filesystem watcher directly
# ============================================================================
if __name__ == "__main__":
    # Create watcher
    config = {
        'watch_path': 'memory/Watched_Folder',
        'file_patterns': ['*.md', '*.txt'],
        'recursive': False,
        'exclude_patterns': ['.tmp', '.temp', '~', '.swp', '.lock'],
        'move_after': False
    }

    watcher = FilesystemWatcher(config)

    print("📁 Starting filesystem watcher (press Ctrl+C to stop)")
    print(f"   Watching: {config['watch_path']}")
    print(f"   Drop .md or .txt files there to test")

    watcher.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Stopping filesystem watcher...")
        watcher.stop()
        print("✅ Done")
