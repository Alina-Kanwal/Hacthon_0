#!/usr/bin/env python3
"""
Approval Watcher – watcher_03_approval

Monitors the Approved/ folder for human-approved actions and creates
signal files in Inbox/ to trigger execution by the action executor.

This is the second half of the HITL workflow:
1. Claude creates approval request → Pending_Approval/
2. Human reviews → moves to Approved/
3. This watcher detects → creates signal in Inbox/
4. Action executor picks up signal → executes action
"""

import os
import sys
import json
import shutil
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler, FileCreatedEvent, DirCreatedEvent
except ImportError:
    print("⚠️ 'watchdog' package not installed")
    print("   Install: pip install watchdog")
    sys.exit(1)

# Add parent directory to path to import base_watcher
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from base_watcher import BaseWatcher


class ApprovalWatcher(BaseWatcher):
    """
    Approval Watcher – monitors Approved/ folder for greenlit actions.

    When a human moves an approval folder from Pending_Approval/ to Approved/,
    this watcher:
    1. Reads the action_payload.json
    2. Creates a signal file in Inbox/ with approval info
    3. The action executor (separate system) picks up the signal and executes

    Config:
        - approved_path: Path to Approved/ folder (default: memory/Approved/)
        - signal_format: Format for signal files (default: "approved-{action-id}.md")
    """

    def __init__(self, config: Dict[str, Any]):
        BaseWatcher.__init__(self, "approval", config)

        # Paths
        self.approved_path = Path(config.get('approved_path', 'memory/Approved'))
        self.pending_path = Path(config.get('pending_path', 'memory/Pending_Approval'))
        self.done_path = Path(config.get('done_path', 'memory/Done'))

        # Signal format
        self.signal_format = config.get('signal_format', 'approved-{action_id}.md')

        # Track processed approvals
        self.processed_approvals: set = set()

        # Ensure directories exist
        self.approved_path.mkdir(parents=True, exist_ok=True)
        self.pending_path.mkdir(parents=True, exist_ok=True)
        self.done_path.mkdir(parents=True, exist_ok=True)

        self.log(f"✅ Initialized: Approval Watcher")
        self.log(f"   Monitoring: {self.approved_path}")
        self.log(f"   Signals to: {self.INBOX_DIR}")

    def watch(self):
        """Main monitoring loop - uses watchdog to watch for new approved folders."""
        # Start watchdog observer
        self.observer = Observer()
        self.observer.schedule(self, str(self.approved_path), recursive=False)
        self.observer.start()

        self.log(f"👀 Approval watcher started")

        # Also check for existing approved folders on startup
        self._process_existing_approvals()

        # Keep thread alive
        while self.is_running:
            time.sleep(1)

    def cleanup(self):
        """Stop the watchdog observer."""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self.log(f"✅ Approval watcher stopped")

    def _process_existing_approvals(self):
        """Process any approval folders that already exist in Approved/."""
        for item in self.approved_path.iterdir():
            if item.is_dir():
                self.log(f"📁 Found existing approval: {item.name}")
                self._process_approval_folder(item)

    def on_created(self, event):
        """
        Handle new approval folder creation in Approved/.

        Called when a human moves a folder from Pending_Approval/ to Approved/.
        """
        # We only care about directories (approval folders)
        if not event.is_directory:
            return

        approval_folder = Path(event.src_path)

        self.log(f"✅ New approval detected: {approval_folder.name}")

        # Small delay to ensure all files are copied
        time.sleep(0.5)

        # Process the approval
        self._process_approval_folder(approval_folder)

    def _process_approval_folder(self, approval_folder: Path):
        """
        Process an approved action folder.

        1. Read action_payload.json
        2. Create signal file in Inbox/
        3. Log the approval
        4. Optionally move to Done/ after signaling
        """
        try:
            # Check if already processed
            if str(approval_folder) in self.processed_approvals:
                return

            # Read action payload
            payload_file = approval_folder / "action_payload.json"

            if not payload_file.exists():
                self.log(f"⚠️ No action_payload.json in {approval_folder.name}")
                return

            with open(payload_file, 'r', encoding='utf-8') as f:
                payload_data = json.load(f)

            action_type = payload_data.get('action_type', 'UNKNOWN')
            action_id = payload_data.get('action_id', approval_folder.name)

            self.log(f"📋 Action Type: {action_type}")
            self.log(f"🆔 Action ID: {action_id}")

            # Create signal file in Inbox
            signal_path = self._create_approval_signal(payload_data, approval_folder)

            if signal_path:
                self.log(f"✅ Created approval signal: {signal_path.name}")

                # Mark as processed
                self.processed_approvals.add(str(approval_folder))

                # Optional: Archive to Done after signaling
                # (Can be configured via config)
                # self._archive_approval(approval_folder)

        except Exception as e:
            self.log(f"❌ Error processing approval folder: {e}")
            import traceback
            self.log(f"📋 Traceback:\n{traceback.format_exc()}")

    def _create_approval_signal(self, payload_data: Dict[str, Any], approval_folder: Path) -> Optional[Path]:
        """
        Create a signal file in Inbox/ to trigger action execution.

        The signal file contains:
        - Reference to the approval folder
        - Action type and ID
        - Brief summary
        """

        action_type = payload_data.get('action_type', 'UNKNOWN')
        action_id = payload_data.get('action_id', approval_folder.name)
        created = payload_data.get('created', datetime.now().isoformat())

        # Read proposed_action.md for context
        proposed_action_file = approval_folder / "proposed_action.md"
        summary = "Action approved by human"

        if proposed_action_file.exists():
            try:
                content = proposed_action_file.read_text(encoding='utf-8')
                # Extract first line as summary
                first_line = content.split('\n')[0]
                if first_line.startswith('#'):
                    summary = first_line.lstrip('#').strip()
            except:
                pass

        # Create signal file content
        signal_content = f"""---
source: approval-watcher
type: approval-signal
action_type: {action_type}
action_id: {action_id}
approval_folder: {approval_folder}
approved_at: {datetime.now().isoformat()}
original_request: {created}
---

# ✅ Action Approved: {action_type}

**Action ID:** {action_id}
**Approved At:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## Summary

{summary}

## Action Location

Full approval details and payload are in:
```
{approval_folder}/
├── proposed_action.md
├── action_payload.json
└── reasoning.md
```

## Next Steps

The action executor will:
1. Read the action payload from the approval folder
2. Execute the action via the appropriate MCP server
3. Report results back to this folder
4. Move to Done/ when complete

---

*This action was approved by a human. Proceed with execution.*
"""

        # Write signal to Inbox
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        signal_filename = f"approved_{action_type.lower()}_{timestamp}.md"
        signal_path = self.INBOX_DIR / signal_filename

        signal_path.write_text(signal_content, encoding='utf-8')

        return signal_path

    def _archive_approval(self, approval_folder: Path):
        """Move processed approval folder to Done/."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            archive_name = f"{timestamp}_{approval_folder.name}"
            archive_path = self.done_path / archive_name

            shutil.move(str(approval_folder), str(archive_path))

            self.log(f"📦 Archived to Done: {archive_name}")

        except Exception as e:
            self.log(f"⚠️ Could not archive approval: {e}")


# ============================================================================
# FOR TESTING: Run approval watcher directly
# ============================================================================
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Approval Watcher – Test')
    parser.add_argument('--create-test', action='store_true', help='Create a test approval')
    parser.add_argument('--approve-test', action='store_true', help='Move test to Approved')

    args = parser.parse_args()

    # Create test approval if requested
    if args.create_test:
        test_folder = Path("memory/Pending_Approval/pending_TEST-ACTION_20260303_120000_test")

        test_folder.mkdir(parents=True, exist_ok=True)

        # Create proposed_action.md
        (test_folder / "proposed_action.md").write_text("""# Proposed Action: Test Action

**Action Type:** TEST-ACTION
**Priority:** LOW
**Risk Level:** LOW

This is a test action to verify the HITL workflow.
""")

        # Create action_payload.json
        (test_folder / "action_payload.json").write_text(json.dumps({
            "action_type": "TEST-ACTION",
            "action_id": "TEST-ACTION_20260303_120000_test",
            "created": datetime.now().isoformat(),
            "created_by": "Digital FTE",
            "payload": {
                "test": "data"
            }
        }, indent=2))

        # Create reasoning.md
        (test_folder / "reasoning.md").write_text("""# Reasoning for Test Action

This is a test to verify the HITL approval workflow.
""")

        print(f"✅ Created test approval: {test_folder}")
        print(f"   To test: mv {test_folder} memory/Approved/")

    # Move test to Approved if requested
    elif args.approve_test:
        test_folder = Path("memory/Pending_Approval/pending_TEST-ACTION_20260303_120000_test")

        if test_folder.exists():
            approved_path = Path("memory/Approved") / test_folder.name
            shutil.move(str(test_folder), str(approved_path))
            print(f"✅ Moved to Approved: {approved_path}")
        else:
            print(f"❌ Test folder not found: {test_folder}")

    # Run watcher normally
    else:
        config = {
            'approved_path': 'memory/Approved',
            'pending_path': 'memory/Pending_Approval',
            'done_path': 'memory/Done'
        }

        watcher = ApprovalWatcher(config)

        print("👀 Starting Approval Watcher (press Ctrl+C to stop)")
        watcher.start()

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Stopping Approval Watcher...")
            watcher.stop()
            print("✅ Done")
