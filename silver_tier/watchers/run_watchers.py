#!/usr/bin/env python3
"""
Watcher Launcher – Silver Tier

Launches multiple watchers in parallel.

This script:
1. Loads watcher configurations
2. Initializes all enabled watchers
3. Starts them in background threads
4. Monitors their health
5. Handles graceful shutdown

Usage:
    python watchers/run_watchers.py           # Start all watchers
    python watchers/run_watchers.py --list    # List available watchers
    python watchers/run_watchers.py --gmail   # Start only Gmail watcher
    python watchers/run_watchers.py --fs      # Start only filesystem watcher
"""

import os
import sys
import time
import signal
import threading
import argparse
from pathlib import Path
from typing import Dict, List, Any

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    # Load .env from the silver_tier directory
    env_path = Path(__file__).parent.parent / '.env'
    load_dotenv(env_path)
except ImportError:
    print("⚠️ 'python-dotenv' package not installed")
    print("   Install: pip install python-dotenv")
    print("   Or set environment variables manually")

# Add watchers directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Fix Windows encoding
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')


class WatcherLauncher:
    """
    Manages multiple watchers running in parallel.
    """

    def __init__(self):
        self.watchers: Dict[str, Any] = {}
        self.running = False
        self.shutdown_event = threading.Event()

        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        print(f"\n🛑 Received shutdown signal, stopping all watchers...")
        self.shutdown_event.set()

    def load_config(self) -> Dict[str, Any]:
        """
        Load configuration from environment variables.

        Returns:
            Configuration dictionary for all watchers
        """
        config = {
            'gmail': {
                'enabled': os.getenv('GMAIL_ENABLED', 'false').lower() == 'true',
                'imap_host': os.getenv('IMAP_HOST', 'imap.gmail.com'),
                'imap_port': int(os.getenv('IMAP_PORT', '993')),
                'imap_user': os.getenv('IMAP_USER', ''),
                'imap_pass': os.getenv('IMAP_PASS', ''),
                'poll_interval': int(os.getenv('GMAIL_POLL_INTERVAL', '60'))
            },
            'filesystem': {
                'enabled': os.getenv('FILESYSTEM_ENABLED', 'true').lower() == 'true',
                'watch_path': os.getenv('FILESYSTEM_WATCH_PATH', 'memory/Watched_Folder'),
                'file_patterns': ['*.md', '*.txt'],
                'recursive': False,
                'exclude_patterns': ['.tmp', '.temp', '~', '.swp', '.lock'],
                'move_after': False
            },
            'approval': {
                'enabled': os.getenv('APPROVAL_ENABLED', 'true').lower() == 'true',
                'approved_path': 'memory/Approved',
                'pending_path': 'memory/Pending_Approval',
                'done_path': 'memory/Done'
            }
        }

        return config

    def init_watchers(self, config: Dict[str, Any], watchers_to_start: List[str] = None):
        """
        Initialize watchers based on configuration.

        Args:
            config: Configuration dictionary
            watchers_to_start: List of watcher names to start (None = all)
        """
        # Import watchers (using underscore naming for Python modules)
        # Note: sys.path already set at top of this file
        from watcher_01_gmail.gmail_watcher import GmailWatcher
        from watcher_02_filesystem.filesystem_watcher import FilesystemWatcher
        from watcher_03_approval.approval_watcher import ApprovalWatcher

        watcher_classes = {
            'gmail': GmailWatcher,
            'filesystem': FilesystemWatcher,
            'approval': ApprovalWatcher
        }

        # If specific watchers requested, only start those
        if watchers_to_start:
            for name in watchers_to_start:
                if name in watcher_classes:
                    watcher_config = config.get(name, {})
                    if watcher_config.get('enabled', True):
                        self.watchers[name] = watcher_classes[name](watcher_config)
                else:
                    print(f"⚠️ Unknown watcher: {name}")
        else:
            # Initialize all enabled watchers
            for name, watcher_class in watcher_classes.items():
                watcher_config = config.get(name, {})
                if watcher_config.get('enabled', True):
                    self.watchers[name] = watcher_class(watcher_config)

        if not self.watchers:
            print("❌ No watchers enabled or configured")
            print("   Set GMAIL_ENABLED=true or FILESYSTEM_ENABLED=true")
            sys.exit(1)

    def start(self):
        """Start all watchers in parallel."""
        print("=" * 70)
        print("🚀 Digital FTE – Watcher Launcher (Silver Tier)")
        print("=" * 70)
        print()

        self.running = True

        # Start each watcher
        for name, watcher in self.watchers.items():
            print(f"▶️ Starting {name} watcher...")
            try:
                watcher.start()
            except Exception as e:
                print(f"❌ Failed to start {name} watcher: {e}")

        print()
        print("-" * 70)
        print(f"✅ {len(self.watchers)} watcher(s) running")
        print(f"📥 Writing to: memory/Inbox/")
        print()
        print("⌨️ Press Ctrl+C to stop all watchers")
        print("-" * 70)
        print()

    def stop(self):
        """Stop all watchers gracefully."""
        if not self.running:
            return

        print()
        print("🛑 Stopping all watchers...")

        for name, watcher in self.watchers.items():
            print(f"   Stopping {name}...")
            try:
                watcher.stop()
            except Exception as e:
                print(f"   ⚠️ Error stopping {name}: {e}")

        self.running = False
        print("✅ All watchers stopped")

    def monitor(self):
        """Monitor watcher health and wait for shutdown."""
        try:
            # Wait for shutdown signal
            while not self.shutdown_event.is_set():
                time.sleep(1)

                # Optional: Check watcher health here
                # (e.g., restart crashed watchers)

        except KeyboardInterrupt:
            pass
        finally:
            self.stop()

    def list_available(self):
        """List all available watchers."""
        print("=" * 70)
        print("📋 Available Watchers")
        print("=" * 70)
        print()
        print("1. gmail           – Gmail IMAP email polling")
        print("2. filesystem      – File system monitoring")
        print("3. approval        – HITL approval monitoring")
        print()
        print("Usage:")
        print("  python watchers/run_watchers.py           # Start all enabled watchers")
        print("  python watchers/run_watchers.py --gmail   # Start only Gmail watcher")
        print("  python watchers/run_watchers.py --fs      # Start only filesystem watcher")
        print("  python watchers/run_watchers.py --approval # Start only approval watcher")
        print()
        print("Configuration:")
        print("  Set environment variables or edit config files:")
        print("  - GMAIL_ENABLED=true (requires IMAP_USER and IMAP_PASS)")
        print("  - FILESYSTEM_ENABLED=true")


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================
def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Digital FTE Watcher Launcher')
    parser.add_argument('--list', action='store_true', help='List available watchers')
    parser.add_argument('--gmail', action='store_true', help='Start only Gmail watcher')
    parser.add_argument('--fs', '--filesystem', action='store_true', help='Start only filesystem watcher')
    parser.add_argument('--approval', action='store_true', help='Start only approval watcher')
    parser.add_argument('--config', help='Path to config file (future: YAML support)')

    args = parser.parse_args()

    launcher = WatcherLauncher()

    # Handle --list
    if args.list:
        launcher.list_available()
        return

    # Load configuration
    config = launcher.load_config()

    # Determine which watchers to start
    watchers_to_start = None
    if args.gmail:
        watchers_to_start = ['gmail']
    elif args.fs or args.filesystem:
        watchers_to_start = ['filesystem']
    elif args.approval:
        watchers_to_start = ['approval']
        watchers_to_start = ['filesystem']

    # Initialize watchers
    launcher.init_watchers(config, watchers_to_start)

    # Start watchers
    launcher.start()

    # Monitor and wait for shutdown
    launcher.monitor()


if __name__ == "__main__":
    main()
