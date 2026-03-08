#!/usr/bin/env python3
"""
Gmail Watcher – watcher-01-gmail

Monitors Gmail inbox via IMAP and writes new emails to the unified Inbox.

Extracted from watcher.py GmailPoller class.
"""

import os
import sys
import imaplib
import email
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, Set

# Add parent directory to path to import base_watcher
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from base_watcher import BaseWatcher


class GmailWatcher(BaseWatcher):
    """
    Gmail IMAP Watcher.

    Polls Gmail inbox for unread emails and writes them to the unified Inbox.

    Config:
        - imap_host: IMAP server (default: imap.gmail.com)
        - imap_port: IMAP port (default: 993)
        - imap_user: Gmail address
        - imap_pass: App password (NOT regular password)
        - poll_interval: Seconds between polls (default: 60)

    Environment variables (for credentials):
        - IMAP_HOST, IMAP_PORT, IMAP_USER, IMAP_PASS
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__("gmail", config)

        # IMAP configuration
        self.imap_host = config.get('imap_host', os.getenv('IMAP_HOST', 'imap.gmail.com'))
        self.imap_port = config.get('imap_port', int(os.getenv('IMAP_PORT', '993')))
        self.imap_user = config.get('imap_user', os.getenv('IMAP_USER', ''))
        self.imap_pass = config.get('imap_pass', os.getenv('IMAP_PASS', ''))
        self.poll_interval = config.get('poll_interval', 60)

        # Track processed emails to avoid duplicates
        self.processed_emails: Set[str] = set()
        self._lock = None

        # Validate configuration
        if not self.imap_user or not self.imap_pass:
            self.log(f"⚠️ Gmail credentials not configured - watcher will not fetch emails")
            self.log(f"   Set IMAP_USER and IMAP_PASS in config or environment variables")

    def watch(self):
        """Main monitoring loop - poll Gmail every poll_interval seconds."""
        self.log(f"📧 Starting Gmail polling (every {self.poll_interval}s)")

        poll_count = 0

        while self.is_running:
            try:
                # Fetch new emails
                new_count = self.fetch_emails()

                if new_count > 0:
                    self.log(f"📧 Fetched {new_count} new email(s)")

                poll_count += 1

                # Log every 10 polls
                if poll_count % 10 == 0:
                    self.log(f"📧 Gmail polling active ({poll_count} polls, {len(self.processed_emails)} total processed)")

            except Exception as e:
                self.log(f"⚠️ Email fetch error: {e}")

            # Wait for next poll
            time.sleep(self.poll_interval)

    def cleanup(self):
        """Cleanup resources - close any open connections."""
        self.log("📧 Gmail watcher cleanup complete")

    def fetch_emails(self) -> int:
        """
        Fetch unread emails from Gmail and write to Inbox.

        Returns:
            Number of new emails fetched
        """
        # Check if configured
        if not self.imap_user or not self.imap_pass:
            return 0

        new_emails = []

        try:
            # Connect to IMAP server
            mail = imaplib.IMAP4_SSL(self.imap_host, self.imap_port)
            mail.login(self.imap_user, self.imap_pass)
            mail.select('inbox')

            # Search for unread emails
            status, messages = mail.search(None, '(UNSEEN)')
            if status != 'OK':
                return 0

            email_ids = messages[0].split()

            # Process each unread email
            for eid in email_ids:
                # Skip if already processed
                if eid in self.processed_emails:
                    continue

                # Fetch email
                status, msg_data = mail.fetch(eid, '(RFC822)')
                if status != 'OK':
                    continue

                raw_email = msg_data[0][1]
                msg = email.message_from_bytes(raw_email)

                # Extract email data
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

                # Build email content
                email_content = f"""**From:** {email_from}
**Date:** {email_date}
**Subject:** {email_subject}

---

{body}
"""

                # Write to unified Inbox
                self.write_to_inbox(
                    content=email_content,
                    metadata={
                        'source': 'gmail',
                        'type': 'email',
                        'from': email_from,
                        'subject': email_subject,
                        'timestamp': datetime.now().isoformat(),
                        'raw_data': f"Email ID: {eid.decode() if isinstance(eid, bytes) else eid}"
                    }
                )

                new_emails.append(email_subject)
                self.processed_emails.add(eid)

            # Close connection
            mail.close()
            mail.logout()

        except imaplib.IMAP4.error as e:
            self.log(f"⚠️ IMAP error: {e}")
        except Exception as e:
            self.log(f"⚠️ Email fetch error: {e}")

        return len(new_emails)

    def check_config(self) -> bool:
        """Check if Gmail configuration is present."""
        return bool(self.imap_user and self.imap_pass)


# ============================================================================
# FOR TESTING: Run Gmail watcher directly
# ============================================================================
if __name__ == "__main__":
    import python_dotenv

    # Load .env file if exists
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    # Create watcher
    config = {
        'imap_host': os.getenv('IMAP_HOST', 'imap.gmail.com'),
        'imap_port': int(os.getenv('IMAP_PORT', '993')),
        'imap_user': os.getenv('IMAP_USER', ''),
        'imap_pass': os.getenv('IMAP_PASS', ''),
        'poll_interval': 60
    }

    watcher = GmailWatcher(config)

    if not watcher.check_config():
        print("❌ Gmail not configured")
        print("   Set IMAP_USER and IMAP_PASS environment variables")
        sys.exit(1)

    print("📧 Starting Gmail watcher (press Ctrl+C to stop)")
    watcher.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Stopping Gmail watcher...")
        watcher.stop()
        print("✅ Done")
