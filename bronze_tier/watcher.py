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
- 10-second per-file debounce
- Process only on creation (ignore modify if processed)
- Copy then remove to Done (safer than move)
- Skip if action file exists
- Delete duplicate action files
- Ultimate race condition fix with copy2 + os.remove

Usage:
    python watcher.py

Silver Tier Additions:
- WhatsApp_Inbox monitoring
- Channel-aware processing
- Enhanced logging
- Proper debouncing with timestamps
- Copy to Done then remove (avoids race conditions)
- Duplicate action file cleanup
- 2-second sleep after action file creation
- Copy-then-remove strategy for safety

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
import hashlib
import shutil
from pathlib import Path
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# ==============================================================================
# CONFIGURATION
# ==============================================================================
INBOX_DIR = Path("memory/Inbox")
WHATSAPP_INBOX_DIR = Path("memory/WhatsApp_Inbox")
LOGS_DIR = Path("memory/Logs")
DONE_DIR = Path("memory/Done")
NEEDS_ACTION_DIR = Path("memory/Needs_Action")
BRAIN_SCRIPT = Path("simple_brain.py")
DEBOUNCE_SECONDS = 10  # 10-second debounce per file
GMAIL_POLL_INTERVAL = 60  # seconds
COPY_PAUSE_SECONDS = 3  # 3-second pause after action file creation (increased for Windows file handle release)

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
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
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
    temp_patterns = ['.tmp', '.temp', '~', '.swp', '.lock', '._', '~$']
    return any(filename.endswith(pattern) or pattern in filename for pattern in temp_patterns)


def get_file_hash(file_path: Path) -> str:
    """Calculate MD5 hash of file content for duplicate detection."""
    try:
        with open(file_path, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()
    except Exception:
        return ""


def action_file_exists(action_name: str) -> bool:
    """Check if action file already exists in Needs_Action or Done."""
    # Check Needs_Action
    needs_action_pattern = f"*{action_name}*"
    if list(NEEDS_ACTION_DIR.glob(needs_action_pattern)):
        return True

    # Check Done
    if list(DONE_DIR.glob(needs_action_pattern)):
        return True

    return False


def get_action_file_count(action_name: str) -> int:
    """Get current count of action files for this name (before processing)."""
    needs_action_pattern = f"*{action_name}*"
    return len(list(NEEDS_ACTION_DIR.glob(needs_action_pattern)))


def was_action_file_created(action_name: str, initial_count: int) -> bool:
    """Check if new action file was created during processing."""
    current_count = len(list(NEEDS_ACTION_DIR.glob(f"*{action_name}*")))
    return current_count > initial_count


def delete_duplicate_action_files():
    """Find and delete duplicate action files in Needs_Action."""
    try:
        if not NEEDS_ACTION_DIR.exists():
            return

        # Group files by similar names (first 50 chars)
        file_groups = {}
        for file in NEEDS_ACTION_DIR.iterdir():
            if file.is_file() and file.suffix == '.md':
                # Use first part of filename as key
                key = file.stem[:50]
                if key not in file_groups:
                    file_groups[key] = []
                file_groups[key].append(file)

        # Delete duplicates (keep newest)
        deleted_count = 0
        for key, files in file_groups.items():
            if len(files) > 1:
                # Sort by modification time, keep newest
                files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
                for duplicate in files[1:]:  # Skip first (newest)
                    try:
                        duplicate.unlink()
                        deleted_count += 1
                    except Exception:
                        pass

        if deleted_count > 0:
            print(f"🧹 Deleted {deleted_count} duplicate action file(s)")

    except Exception as e:
        print(f"⚠️ Error deleting duplicates: {e}")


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
                    pass

        if cleaned > 0:
            print(f"🧹 Cleaned up {cleaned} temp file(s) from {directory.name}")
    except Exception as e:
        print(f"⚠️ Error cleaning temp files: {e}")


def copy_to_done(file_path: Path, channel: str = "Unknown", log_func=None) -> bool:
    """
    Copy processed file to Done directory, then remove original.

    ULTIMATE RACE CONDITION FIX:
    - Uses shutil.copy2 to copy file (preserves metadata)
    - If copy fails, original is untouched
    - After successful copy, removes original with os.remove
    - Uses os.path.abspath for all paths
    - 2-second pause before operations
    - Logs each step (copy, remove)
    - Handles missing files gracefully

    Returns:
        bool: True if copy succeeded (even if remove fails), False otherwise
    """
    try:
        # CRITICAL: Use os.path.abspath for absolute paths
        source_path = os.path.abspath(str(file_path))

        # CRITICAL: Check if source exists before any operations
        source_path_obj = Path(source_path)
        if not source_path_obj.exists():
            if log_func:
                log_func(f"⚠️ [{channel}] Source file does not exist - skipping all operations")
                log_func(f"   Missing: {source_path}")
            return False

        # Get source size for logging (but don't fail if check fails)
        source_size = 0
        try:
            source_size = source_path_obj.stat().st_size
        except:
            source_size = -1  # Unknown size

        if log_func:
            log_func(f"📄 [{channel}] Source file size: {source_size} bytes")

        # Ensure Done directory exists
        DONE_DIR.mkdir(parents=True, exist_ok=True)

        # Create unique filename in Done
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        stem = file_path.stem
        suffix = file_path.suffix
        done_filename = f"{stem}_{timestamp}{suffix}"
        done_path = DONE_DIR / done_filename
        dest_path = os.path.abspath(str(done_path))

        # Log paths before operations
        if log_func:
            log_func(f"📦 [{channel}] Preparing copy-to-Done operation:")
            log_func(f"   Source: {source_path}")
            log_func(f"   Dest:   {dest_path}")

        # CRITICAL: 2-second pause to let action file creation settle
        if log_func:
            log_func(f"⏳ [{channel}] Pausing {COPY_PAUSE_SECONDS}s after action file created...")
        time.sleep(COPY_PAUSE_SECONDS)

        # CRITICAL: Re-check source existence after pause
        if not os.path.exists(source_path):
            if log_func:
                log_func(f"⚠️ [{channel}] Source file gone after pause - skipping")
                log_func(f"   Was: {source_path}")
            return False

        # STEP 1: Copy file using manual read/write (more reliable on Windows)
        if log_func:
            log_func(f"📋 [{channel}] Step 1: Copying file to Done...")

        try:
            # Manual copy with retry - more reliable than shutil.copy2 on Windows
            # when file handles might be locked
            max_retries = 3
            copy_success = False

            for attempt in range(max_retries):
                try:
                    # Read source file content
                    with open(source_path, 'rb') as src_file:
                        content = src_file.read()

                    # Write to destination
                    with open(dest_path, 'wb') as dst_file:
                        dst_file.write(content)

                    copy_success = True
                    if log_func:
                        log_func(f"✅ [{channel}] Copy successful: {done_filename} ({len(content)} bytes)")
                    break

                except (IOError, OSError) as e:
                    if attempt < max_retries - 1:
                        if log_func:
                            log_func(f"⚠️ [{channel}] Copy attempt {attempt + 1} failed: {e}, retrying...")
                        time.sleep(0.5)
                    else:
                        raise

            if not copy_success:
                raise Exception("All copy attempts failed")

        except Exception as e:
            if log_func:
                log_func(f"❌ [{channel}] Copy failed: {type(e).__name__}: {e}")
                log_func(f"   Original file preserved at: {source_path}")
            return False

        # STEP 2: Verify copy succeeded before removing original
        dest_path_obj = Path(dest_path)
        if not dest_path_obj.exists():
            if log_func:
                log_func(f"❌ [{channel}] Copy verification failed - destination doesn't exist")
                log_func(f"   Expected: {dest_path}")
                log_func(f"   Original preserved at: {source_path}")
            return False

        # Check destination size (for logging, don't fail if check fails)
        dest_size = 0
        try:
            dest_size = dest_path_obj.stat().st_size
        except:
            dest_size = -1  # Unknown size

        if log_func:
            log_func(f"✅ [{channel}] Copy completed: source={source_size} bytes, dest={dest_size} bytes")

        # STEP 3: Remove original file
        if log_func:
            log_func(f"🗑️  [{channel}] Step 2: Removing original file...")

        try:
            os.remove(source_path)
            if log_func:
                log_func(f"✅ [{channel}] Original removed: {source_path}")
        except FileNotFoundError:
            # File already gone - not an error since we have the copy
            if log_func:
                log_func(f"⚠️ [{channel}] Remove skipped - file gone")
                log_func(f"   Source already removed by another process: {source_path}")
                log_func(f"   ✅ Copy safe at: {dest_path}")
        except OSError as e:
            if log_func:
                log_func(f"⚠️ [{channel}] Remove failed (OSError): {e}")
                log_func(f"   errno: {e.errno if hasattr(e, 'errno') else 'N/A'}")
                # Check current state
                if os.path.exists(source_path):
                    log_func(f"   ⚠️ Original still exists at: {source_path}")
                    log_func(f"   ✅ But we have a safe copy at: {dest_path}")
                else:
                    log_func(f"   ✅ Original gone, copy safe at: {dest_path}")
        except Exception as e:
            if log_func:
                log_func(f"⚠️ [{channel}] Remove failed: {type(e).__name__}: {e}")
                log_func(f"   ✅ Copy safe at: {dest_path}")

        # Success as long as copy worked
        return True

    except Exception as e:
        if log_func:
            log_func(f"💥 [{channel}] Unexpected error in copy-to-Done: {type(e).__name__}: {e}")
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
            mail = imaplib.IMAP4_SSL(EMAIL_CONFIG['IMAP_HOST'], EMAIL_CONFIG['IMAP_PORT'])
            mail.login(EMAIL_CONFIG['IMAP_USER'], EMAIL_CONFIG['IMAP_PASS'])
            mail.select('inbox')

            status, messages = mail.search(None, '(UNSEEN)')
            if status != 'OK':
                return

            email_ids = messages[0].split()
            new_emails = []

            with self._lock:
                for eid in email_ids:
                    if eid in self.processed_emails:
                        continue

                    status, msg_data = mail.fetch(eid, '(RFC822)')
                    if status != 'OK':
                        continue

                    raw_email = msg_data[0][1]
                    msg = email.message_from_bytes(raw_email)

                    email_from = msg.get('From', '')
                    email_subject = msg.get('Subject', '(No Subject)')
                    email_date = msg.get('Date', '')

                    body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            if part.get_content_type() == "text/plain":
                                body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                                break
                    else:
                        body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')

                    email_content = f"""# Email: {email_subject}

**From:** {email_from}
**Date:** {email_date}
**Subject:** {email_subject}

---

{body}
"""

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

            time.sleep(GMAIL_POLL_INTERVAL)

    def start(self, log_func):
        """Start polling in background thread."""
        self.log_function = log_func
        thread = threading.Thread(target=self.poll_loop, daemon=True)
        thread.start()
        return thread


# ==============================================================================
# FILE SYSTEM WATCHER (Silver Tier - Creation Only with 10s Debounce)
# ==============================================================================
class DigitalFTEWatcher(FileSystemEventHandler):
    """
    Handles file system events with proper debouncing.

    Features:
    - 10-second per-file debounce using timestamps
    - Processes ONLY on creation (ignores modify if already processed)
    - Copies to Done then removes original (safer than move)
    - Skips if action file exists in Needs_Action/Done
    - Deletes duplicate action files
    - 2-second pause after action file creation
    - Copy-then-remove strategy (ultimate race condition fix)
    - Uses os.path.abspath for all paths
    - Only after brain.py success
    """

    def __init__(self):
        super().__init__()
        self.processed_files = set()  # Files that have been fully processed
        self.processing_files = set()  # Files currently being processed
        self.file_timestamps = {}  # Last event timestamp per file for debounce
        self._lock = threading.Lock()  # Thread safety
        self.log_function = None

    def set_logger(self, log_func):
        """Set logging function."""
        self.log_function = log_func

    def _is_within_debounce_window(self, file_path: str) -> bool:
        """Check if file is within debounce window (10 seconds)."""
        if file_path not in self.file_timestamps:
            return False

        elapsed = time.time() - self.file_timestamps[file_path]
        return elapsed < DEBOUNCE_SECONDS

    def _should_process_file(self, file_path: str) -> bool:
        """Check if file should be processed."""
        # Skip temp files
        if is_temp_file(Path(file_path).name):
            return False

        # Skip non-markdown files
        if not file_path.endswith('.md'):
            return False

        with self._lock:
            # Skip if already processed
            if file_path in self.processed_files:
                return False

            # Skip if currently being processed
            if file_path in self.processing_files:
                return False

        return True

    def _update_timestamp(self, file_path: str):
        """Update last event timestamp for file."""
        with self._lock:
            self.file_timestamps[file_path] = time.time()

    def on_created(self, event):
        """
        Handle new file creation.

        This is the ONLY event that triggers processing.
        Files are processed once and then copied to Done.
        """
        if event.is_directory:
            return

        file_path = event.src_path

        # Check if file should be processed
        if not self._should_process_file(file_path):
            return

        # Check debounce window
        if self._is_within_debounce_window(file_path):
            self.log_function(f"⏸️ File within debounce window, skipping: {Path(file_path).name}")
            self._update_timestamp(file_path)
            return

        # Update timestamp
        self._update_timestamp(file_path)

        # Detect channel
        channel = detect_channel(file_path)

        # Check if action file already exists
        file_stem = Path(file_path).stem
        if action_file_exists(file_stem):
            self.log_function(f"⏭️ [{channel}] Action file exists, skipping: {Path(file_path).name}")
            # Still copy to Done to prevent reprocessing
            copy_to_done(Path(file_path), channel, self.log_function)
            with self._lock:
                self.processed_files.add(file_path)
            return

        self.log_function(f"📥 [{channel}] New file detected: {Path(file_path).name}")

        # SIMPLIFIED APPROACH: Just wait a brief moment for file system to settle
        # Then process regardless - let simple_brain.py handle empty files
        time.sleep(0.5)  # 500ms delay for file system to settle

        # Optional: Log file size for debugging (non-blocking)
        try:
            p = Path(file_path)
            if p.exists():
                size = p.stat().st_size
                self.log_function(f"📄 [{channel}] File: {Path(file_path).name} ({size} bytes)")
            else:
                self.log_function(f"⚠️ [{channel}] File doesn't exist: {file_path}")
                return
        except Exception as e:
            self.log_function(f"⚠️ [{channel}] Could not check file size: {e}")
            # Continue anyway - let simple_brain.py try to process it

        # Process the file
        self._process_file(file_path, channel)

    def on_modified(self, event):
        """
        Handle file modifications.

        IMPORTANT: This event is IGNORED if the file was already processed.
        We only care about the initial creation event.
        """
        if event.is_directory:
            return

        file_path = event.src_path

        # Skip if not a markdown file
        if not file_path.endswith('.md'):
            return

        # Skip temp files
        if is_temp_file(Path(file_path).name):
            return

        with self._lock:
            # If already processed, IGNORE modify event completely
            if file_path in self.processed_files:
                return

            # If currently being processed, ignore
            if file_path in self.processing_files:
                return

        # Update timestamp but don't process
        self._update_timestamp(file_path)

    def _process_file(self, file_path: str, channel: str):
        """
        Process file with brain.py.

        Copy to Done ONLY if:
        1. Processing was successful (brain.py returned 0)
        2. Action file was created in Needs_Action
        """
        # Mark as processing
        with self._lock:
            self.processing_files.add(file_path)

        # Get initial action file count before processing
        file_stem = Path(file_path).stem
        initial_action_count = get_action_file_count(file_stem)

        # Delete duplicate action files before processing
        delete_duplicate_action_files()

        # CRITICAL: Process with brain.py first
        self.log_function(f"🧠 [{channel}] Processing: {Path(file_path).name}")
        success = self.process_with_brain(file_path, channel)

        if success:
            # CRITICAL: Only copy after brain.py success
            # Check if action file was created before copying
            if was_action_file_created(file_stem, initial_action_count):
                self.log_function(f"📦 [{channel}] Action file created, copying source to Done: {Path(file_path).name}")
                copy_to_done(Path(file_path), channel, self.log_function)
            else:
                self.log_function(f"⚠️ [{channel}] No action file created, keeping source: {Path(file_path).name}")
        else:
            self.log_function(f"⚠️ [{channel}] Processing failed, keeping file: {Path(file_path).name}")

        # Mark as fully processed
        with self._lock:
            self.processing_files.discard(file_path)
            self.processed_files.add(file_path)

    def process_with_brain(self, file_path: str, channel: str = "Unknown") -> bool:
        """
        Execute brain.py to process the file.

        Returns True only if brain.py succeeds (exit code 0).
        """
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

        print(log_message)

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

    # Delete duplicate action files
    delete_duplicate_action_files()

    print(f"📁 Directory structure verified/created")
    print(f"   - Monitoring: {INBOX_DIR.name}")
    print(f"   - Monitoring: {WHATSAPP_INBOX_DIR.name}")
    print(f"   - Done folder: {DONE_DIR.name}")
    print(f"   - Action folder: {NEEDS_ACTION_DIR.name}")


def check_brain_exists():
    """Verify brain.py exists."""
    if not BRAIN_SCRIPT.exists():
        print(f"❌ Error: {BRAIN_SCRIPT} not found!")
        return False
    return True


def main():
    """Main entry point for the watcher."""
    print("=" * 70)
    print("🤖 Digital FTE Watcher – Silver Tier (Creation + 10s Debounce)")
    print("=" * 70)

    # Setup
    setup_directories()

    if not check_brain_exists():
        sys.exit(1)

    # Create event handler
    event_handler = DigitalFTEWatcher()
    event_handler.set_logger(event_handler.log_event)

    # Create observer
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
    print("🔧 Mode: Process on CREATION only (10s debounce per file)")
    print("   → Modify events ignored if file already processed")
    print("   → Files COPIED to Done then original removed (safer than move)")
    print(f"   → {COPY_PAUSE_SECONDS}s pause after action file created")
    print("   → Uses shutil.copy2 + os.remove (ultimate race condition fix)")
    print("   → Uses os.path.abspath for all paths")
    print("   → Logs copy/remove steps")
    print("   → If remove fails: 'Remove skipped - file gone'")
    print("   → Avoids any operation if file not exists")
    print("   → Only after brain.py success + action file created")
    print("   → Skips if action file already exists")
    print("   → Deletes duplicate action files on startup")
    print("-" * 70)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n🛑 Shutting down watcher...")
        observer.stop()
        observer.join()
        print("✅ Watcher stopped. Have a great day!")


if __name__ == "__main__":
    main()
