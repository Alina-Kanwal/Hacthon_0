#!/usr/bin/env python3
"""
Digital FTE Watcher – Multi-Channel File System Monitor (Silver Tier)

Monitors multiple input channels for new tasks:
- memory/Inbox (general tasks)
- memory/WhatsApp_Inbox (simulated WhatsApp messages)
- Gmail polling (optional)

Features:
- Multi-folder monitoring with recursive observer
- WhatsApp message format detection
- Automatic channel detection
- Background Gmail polling
- Duplicate prevention
- 5-second debounce per file
- Move to Done after successful processing

Usage:
    python watcher.py

Silver Tier Additions:
- WhatsApp_Inbox monitoring
- Recursive filesystem observer
- Channel-aware processing
- Enhanced logging
- Proper debouncing with threading.Timer
- Move processed files to Done directory
- Cleanup of temp files

Security Notes:
    - NEVER commit .env file to version control
    - Use Gmail App Passwords, not regular passwords
"""

import os
import sys
import time
import imaplib
import email
import re
import threading
import subprocess
from pathlib import Path
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# ==============================================================================
# CONFIGURATION (Silver Tier with Improved Debouncing)
# ==============================================================================
INBOX_DIR = Path("memory/Inbox")
WHATSAPP_INBOX_DIR = Path("memory/WhatsApp_Inbox")
LOGS_DIR = Path("memory/Logs")
DONE_DIR = Path("memory/Done")
NEEDS_ACTION_DIR = Path("memory/Needs_Action")
BRAIN_SCRIPT = Path("simple_brain.py")
DEBOUNCE_SECONDS = 5  # Debounce time per file
GMAIL_POLL_INTERVAL = 60  # seconds

# Load email configuration from environment
EMAIL_CONFIG = {
    'IMAP_HOST': os.getenv('IMAP_HOST', 'imap.gmail.com'),
    'IMAP_PORT': int(os.getenv('IMAP_PORT', '993')),
    'IMAP_USER': os.getenv('IMAP_USER', ''),
    'IMAP_PASS': os.getenv('IMAP_PASS', ''),
}


# ==============================================================================
# UTILITY FUNCTIONS
# ==============================================================================
def sanitize_filename(filename: str) -> str:
    """Sanitize email subject for use as filename."""
    # Remove invalid characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Limit length
    if len(filename) > 100:
        filename = filename[:97] + "..."
    return filename.strip()


def detect_channel(file_path: str) -> str:
    """Detect which channel a file came from."""
    path = Path(file_path)

    if WHATSAPP_INBOX_DIR in path.parents or WHATSAPP_INBOX_DIR == path.parent:
        return "WhatsApp"

    if INBOX_DIR in path.parents or INBOX_DIR == path.parent:
        return "Inbox"

    return "Unknown"


def is_temp_file(filename: str) -> bool:
    """Check if file is a temporary file."""
    temp_patterns = [
        '.tmp',
        '.temp',
        '~',
        '.swp',
        '.lock',
        '._',
        '~$',
    ]
    return any(filename.endswith(pattern) or pattern in filename for pattern in temp_patterns)


def cleanup_temp_files(directory: Path):
    """Remove temporary files from directory."""
    try:
        if not directory.exists():
            return

        cleaned = 0
        for file in directory.iterdir():
            if file.is_file() and is_temp_file(file.name):
                try:
                    file.unlink()
                    cleaned += 1
                except Exception:
                    pass  # Skip files that can't be deleted

        if cleaned > 0:
            print(f"🧹 Cleaned up {cleaned} temp file(s) from {directory.name}")
    except Exception as e:
        print(f"⚠️ Error cleaning temp files: {e}")


def move_to_done(file_path: Path, channel: str = "Unknown") -> bool:
    """Move processed file to Done directory."""
    try:
        DONE_DIR.mkdir(parents=True, exist_ok=True)

        # Create unique filename in Done to avoid duplicates
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        stem = file_path.stem
        suffix = file_path.suffix
        done_filename = f"{stem}_{timestamp}{suffix}"
        done_path = DONE_DIR / done_filename

        # Check if file already exists in Done with same content
        for existing_file in DONE_DIR.glob(f"{stem}*"):
            if existing_file.exists() and file_path.exists():
                try:
                    if existing_file.stat().st_size == file_path.stat().st_size:
                        # Same size, might be duplicate - skip moving
                        return True
                except Exception:
                    pass

        # Move the file
        import shutil
        shutil.move(str(file_path), str(done_path))
        return True

    except Exception as e:
        print(f"⚠️ Error moving file to Done: {e}")
        return False


# ==============================================================================
# GMAIL POLLER
# ==============================================================================
class GmailPoller:
    """Polls Gmail for new unread emails in background thread."""

    def __init__(self):
        self.is_running = True
        self.processed_emails = set()
        self.last_poll_time = None
        self.poll_count = 0
        self.log_function = None
        self._lock = threading.Lock()

    def set_logger(self, log_func):
        """Set logging function."""
        self.log_function = log_func

    def check_config(self) -> bool:
        """Check if email configuration is present."""
        if not EMAIL_CONFIG['IMAP_USER'] or not EMAIL_CONFIG['IMAP_PASS']:
            return False
        return True

    def fetch_emails(self):
        """Fetch unread emails from Gmail."""
        if not self.check_config():
            return

        try:
            # Connect to IMAP server
            mail = imaplib.IMAP4_SSL(EMAIL_CONFIG['IMAP_HOST'], EMAIL_CONFIG['IMAP_PORT'])
            mail.login(EMAIL_CONFIG['IMAP_USER'], EMAIL_CONFIG['IMAP_PASS'])
            mail.select('inbox')

            # Search for unread emails
            status, messages = mail.search(None, '(UNSEEN)')
            if status != 'OK':
                return

            email_ids = messages[0].split()
            new_emails = []

            with self._lock:
                for eid in email_ids:
                    # Skip if already processed
                    if eid in self.processed_emails:
                        continue

                    # Fetch email
                    status, msg_data = mail.fetch(eid, '(RFC822)')
                    if status != 'OK':
                        continue

                    # Parse email
                    raw_email = msg_data[0][1]
                    msg = email.message_from_bytes(raw_email)

                    # Extract details
                    email_from = msg.get('From', '')
                    email_subject = msg.get('Subject', '(No Subject)')
                    email_date = msg.get('Date', '')

                    # Extract body
                    body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            if part.get_content_type() == "text/plain":
                                body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                                break
                    else:
                        body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')

                    # Create email content
                    email_content = f"""# Email: {email_subject}

**From:** {email_from}
**Date:** {email_date}
**Subject:** {email_subject}

---

{body}
"""

                    # Save to Inbox
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    safe_subject = sanitize_filename(email_subject)
                    filename = f"email_{timestamp}_{safe_subject}.md"
                    filepath = INBOX_DIR / filename

                    INBOX_DIR.mkdir(parents=True, exist_ok=True)
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write(email_content)

                    new_emails.append(filename)
                    self.processed_emails.add(eid)

            mail.close()
            mail.logout()

            # Log results
            if new_emails:
                self.log_function(f"📧 Fetched {len(new_emails)} new email(s)")
                for filename in new_emails:
                    self.log_function(f"   → {filename}")

            self.poll_count += 1
            self.last_poll_time = datetime.now()

        except Exception as e:
            self.log_function(f"⚠️ Email fetch error: {e}")

    def poll_loop(self):
        """Background polling loop."""
        while self.is_running:
            try:
                self.fetch_emails()
            except Exception as e:
                if self.log_function:
                    self.log_function(f"⚠️ Poll error: {e}")

            # Wait before next poll
            time.sleep(GMAIL_POLL_INTERVAL)

    def start(self, log_func):
        """Start polling in background thread."""
        self.log_function = log_func
        thread = threading.Thread(target=self.poll_loop, daemon=True)
        thread.start()
        return thread


# ==============================================================================
# FILE SYSTEM WATCHER (Silver Tier - Multi-Channel with Improved Debouncing)
# ==============================================================================
class DigitalFTEWatcher(FileSystemEventHandler):
    """Handles file system events across multiple input channels with proper debouncing."""

    def __init__(self):
        super().__init__()
        self.processed_files = set()  # Track files that have been processed
        self.processing_files = set()  # Track files currently being processed
        self.debounce_timers = {}  # Active debounce timers per file
        self.file_timestamps = {}  # Last event timestamp per file
        self._lock = threading.Lock()  # Thread safety for shared state
        self.log_function = None

    def set_logger(self, log_func):
        """Set logging function."""
        self.log_function = log_func

    def _should_process_file(self, file_path: str) -> bool:
        """Check if file should be processed (not temp, not already processed)."""
        # Skip temp files
        if is_temp_file(Path(file_path).name):
            return False

        # Skip non-markdown files
        if not file_path.endswith('.md'):
            return False

        # Skip if already fully processed
        with self._lock:
            if file_path in self.processed_files:
                return False

            # Skip if currently being processed
            if file_path in self.processing_files:
                return False

        return True

    def _cancel_debounce_timer(self, file_path: str):
        """Cancel any existing debounce timer for this file."""
        with self._lock:
            if file_path in self.debounce_timers:
                timer = self.debounce_timers[file_path]
                timer.cancel()
                del self.debounce_timers[file_path]

    def _schedule_debounced_processing(self, file_path: str, event_type: str, channel: str):
        """Schedule processing after debounce period using threading.Timer."""
        # Cancel any existing timer for this file
        self._cancel_debounce_timer(file_path)

        # Create new timer
        def process_after_debounce():
            self._process_file_debounced(file_path, event_type, channel)

        timer = threading.Timer(DEBOUNCE_SECONDS, process_after_debounce)

        with self._lock:
            self.debounce_timers[file_path] = timer

        timer.start()

    def _process_file_debounced(self, file_path: str, event_type: str, channel: str):
        """Process file after debounce period."""
        # Clean up timer
        with self._lock:
            if file_path in self.debounce_timers:
                del self.debounce_timers[file_path]

        # Final check if file should still be processed
        if not self._should_process_file(file_path):
            return

        # Check if file still exists
        if not os.path.exists(file_path):
            self.log_function(f"⚠️ [{channel}] File disappeared: {Path(file_path).name}")
            return

        # Mark as currently processing
        with self._lock:
            self.processing_files.add(file_path)

        # Process the file
        self.log_function(f"🧠 [{channel}] Processing: {Path(file_path).name}")
        success = self.process_with_brain(file_path, channel)

        # Move to Done after successful processing
        if success:
            self.log_function(f"📦 [{channel}] Moving to Done: {Path(file_path).name}")
            move_to_done(Path(file_path), channel)

        # Mark as fully processed
        with self._lock:
            self.processing_files.discard(file_path)
            self.processed_files.add(file_path)

    def on_created(self, event):
        """Handle new file creation with debouncing."""
        if event.is_directory:
            return

        file_path = event.src_path

        # Check if file should be processed
        if not self._should_process_file(file_path):
            return

        # Detect channel
        channel = detect_channel(file_path)
        self.log_function(f"📥 [{channel}] New file: {Path(file_path).name}")

        # Update timestamp
        with self._lock:
            self.file_timestamps[file_path] = time.time()

        # Schedule debounced processing
        self._schedule_debounced_processing(file_path, "created", channel)

    def on_modified(self, event):
        """Handle file modifications with debouncing."""
        if event.is_directory:
            return

        file_path = event.src_path

        # Check if file should be processed
        if not self._should_process_file(file_path):
            return

        now = time.time()

        # Check debounce window
        with self._lock:
            if file_path in self.file_timestamps:
                if now - self.file_timestamps[file_path] < DEBOUNCE_SECONDS:
                    # Within debounce window - reschedule processing
                    self.log_function(f"⏸️ [{channel}] Debouncing modify event: {Path(file_path).name}")
                    self._schedule_debounced_processing(file_path, "modified", detect_channel(file_path))
                    self.file_timestamps[file_path] = now
                    return

        # Update timestamp
        with self._lock:
            self.file_timestamps[file_path] = now

        # Detect channel
        channel = detect_channel(file_path)
        self.log_function(f"✏️ [{channel}] File modified: {Path(file_path).name}")

        # Schedule debounced processing
        self._schedule_debounced_processing(file_path, "modified", channel)

    def process_with_brain(self, file_path: str, channel: str = "Unknown") -> bool:
        """Execute brain.py to process the file."""
        try:
            result = subprocess.call(
                [sys.executable, str(BRAIN_SCRIPT), file_path, channel],
                timeout=120
            )

            if result == 0:
                self.log_function(f"✅ [{channel}] Successfully processed: {Path(file_path).name}")
                return True
            else:
                self.log_function(f"❌ [{channel}] Error processing {Path(file_path).name} (exit code: {result})")
                return False

        except subprocess.TimeoutExpired:
            self.log_function(f"⏱️ [{channel}] Timeout processing: {Path(file_path).name}")
            return False
        except Exception as e:
            self.log_function(f"💥 [{channel}] Exception processing {Path(file_path).name}: {e}")
            return False

    def log_event(self, message: str):
        """Write event to log file and print to console."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_message = f"[{timestamp}] {message}"

        # Print to console
        print(log_message)

        # Write to log file
        log_file = LOGS_DIR / f"watcher_{datetime.now().strftime('%Y-%m-%d')}.log"
        try:
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(log_message + '\n')
        except Exception as e:
            print(f"Failed to write to log file: {e}")


# ==============================================================================
# SETUP & MAIN
# ==============================================================================
def setup_directories():
    """Ensure all required directories exist."""
    directories = [
        INBOX_DIR,
        WHATSAPP_INBOX_DIR,
        LOGS_DIR,
        NEEDS_ACTION_DIR,
        DONE_DIR,
    ]
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)

    # Cleanup temp files
    cleanup_temp_files(INBOX_DIR)
    cleanup_temp_files(WHATSAPP_INBOX_DIR)
    cleanup_temp_files(NEEDS_ACTION_DIR)

    print(f"📁 Directory structure verified/created")
    print(f"   - Monitoring: {INBOX_DIR.name}")
    print(f"   - Monitoring: {WHATSAPP_INBOX_DIR.name}")
    print(f"   - Done folder: {DONE_DIR.name}")


def check_brain_exists():
    """Verify brain.py exists."""
    if not BRAIN_SCRIPT.exists():
        print(f"❌ Error: {BRAIN_SCRIPT} not found!")
        return False
    return True


def main():
    """Main entry point for the watcher."""
    print("=" * 70)
    print("🤖 Digital FTE Watcher – Silver Tier (Multi-Channel + Improved Debounce)")
    print("=" * 70)

    # Setup
    setup_directories()

    if not check_brain_exists():
        sys.exit(1)

    # Create event handler
    event_handler = DigitalFTEWatcher()
    event_handler.set_logger(event_handler.log_event)

    # Create observer (monitor multiple directories)
    observer = Observer()

    # Watch Inbox
    observer.schedule(event_handler, str(INBOX_DIR), recursive=False)
    print(f"👀 Watching: {INBOX_DIR}")

    # Watch WhatsApp_Inbox
    observer.schedule(event_handler, str(WHATSAPP_INBOX_DIR), recursive=False)
    print(f"📱 Watching: {WHATSAPP_INBOX_DIR}")

    # Start observer
    observer.start()

    # Start Gmail poller (if configured)
    gmail_poller = GmailPoller()
    if gmail_poller.check_config():
        print(f"📧 Gmail polling enabled (every {GMAIL_POLL_INTERVAL}s)")
        gmail_thread = gmail_poller.start(event_handler.log_event)
    else:
        print(f"⚠️ Email configuration not found")
        print(f"   To enable: Add IMAP_HOST, IMAP_USER, IMAP_PASS to .env")

    print("-" * 70)
    print("⌨️ Press Ctrl+C to stop")
    print("-" * 70)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n🛑 Shutting down watcher...")

        # Cancel all pending timers
        for file_path, timer in list(event_handler.debounce_timers.items()):
            timer.cancel()

        observer.stop()
        observer.join()
        print("✅ Watcher stopped. Have a great day!")


if __name__ == "__main__":
    main()
