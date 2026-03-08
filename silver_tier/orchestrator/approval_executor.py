#!/usr/bin/env python3
"""
Approval Executor – Silver Tier

Monitors the Approved/ folder and executes actions via MCP servers.

This is the execution layer of the HITL workflow:
1. Monitors Approved/ for new approval folders
2. Reads action_payload.json
3. Executes action via appropriate MCP server
4. Logs results to audit log
5. Moves folder to Done/ with execution results
"""

import os
import sys
import json
import time
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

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
    sys.exit(1)

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler, DirCreatedEvent
except ImportError:
    print("⚠️ 'watchdog' package not installed")
    print("   Install: pip install watchdog")
    sys.exit(1)

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from orchestrator.audit_logger import AuditLogger

# Import MCP servers
sys.path.insert(0, str(Path(__file__).parent.parent))
from mcp_servers.email_mcp.server import EmailMCPServer
from mcp_servers.linkedin_mcp.server import LinkedInMCPServer


class ApprovalExecutor(FileSystemEventHandler):
    """
    Executes approved actions via MCP servers.

    Monitors memory/Approved/ for new approval folders and executes
    the actions using the appropriate MCP server.
    """

    def __init__(self,
                 approved_path: str = "memory/Approved",
                 done_path: str = "memory/Done",
                 poll_interval: int = 30):
        """
        Initialize the approval executor.

        Args:
            approved_path: Path to Approved/ folder
            done_path: Path to Done/ folder
            poll_interval: Seconds between polling checks (default: 30)
        """
        self.approved_path = Path(approved_path)
        self.done_path = Path(done_path)
        self.rejected_path = Path('memory/Rejected')
        self.poll_interval = poll_interval

        # Initialize audit logger
        self.audit_logger = AuditLogger()

        # Initialize MCP servers
        self.mcp_servers = {
            'EMAIL-SEND': EmailMCPServer(),
            'LINKEDIN-POST': LinkedInMCPServer(),
            # Future servers here:
            # 'CALENDAR-CREATE': CalendarMCPServer(),
        }

        # Track processed approvals
        self.processed_approvals: set = set()

        # Ensure directories exist
        self.approved_path.mkdir(parents=True, exist_ok=True)
        self.done_path.mkdir(parents=True, exist_ok=True)
        self.rejected_path.mkdir(parents=True, exist_ok=True)

        # Initialize task scheduler
        from scheduler import TaskScheduler
        self.scheduler = TaskScheduler({})
        self.scheduler_thread = None

        self.log("✅ Approval Executor initialized")
        self.log(f"   Monitoring: {self.approved_path}")
        self.log(f"   Poll interval: {self.poll_interval}s")

    def log(self, message: str):
        """Log message with timestamp."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [APPROVAL-EXECUTOR] {message}")

    def start(self):
        """Start the approval executor in a blocking loop."""
        self.log("▶️ Starting Approval Executor")

        # Start the background task scheduler
        self.scheduler_thread = self.scheduler.start()
        self.log("✅ Task Scheduler running in background")

        # Check for existing approvals on startup
        self.log("🔍 Checking for existing approvals...")
        self._process_existing_approvals()

        # Option 1: Use watchdog for real-time monitoring
        # observer = Observer()
        # observer.schedule(self, str(self.approved_path), recursive=False)
        # observer.start()
        #
        # try:
        #     while True:
        #         time.sleep(1)
        # except KeyboardInterrupt:
        #     observer.stop()
        # observer.join()

        # Option 2: Simple polling (more reliable for this use case)
        self.log(f"🔄 Starting polling loop (interval: {self.poll_interval}s)")
        self.log(f"   Watching: {self.approved_path.absolute()}")
        try:
            poll_count = 0
            while True:
                poll_count += 1
                if poll_count % 10 == 0:  # Log every 10 polls (5 minutes)
                    self.log(f"💓 Polling... (check #{poll_count})")
                try:
                    self._poll_approvals()
                except Exception as e:
                    self.log(f"⚠️ Error during poll: {e}")
                time.sleep(self.poll_interval)
        except KeyboardInterrupt:
            self.log("🛑 Stopping Approval Executor")
            self.scheduler.stop()
            self.log("✅ Task Scheduler stopped")

    def _process_existing_approvals(self):
        """Process any approval folders that already exist in Approved/."""
        for item in self.approved_path.iterdir():
            if item.is_dir():
                self.log(f"📁 Found existing approval: {item.name}")
                self._process_approval(item)

    def _poll_approvals(self):
        """Poll for new approvals (called every poll_interval seconds)."""
        try:
            # Check for new approval folders
            items = list(self.approved_path.iterdir())
            if items:
                self.log(f"🔎 Polling: Found {len(items)} item(s) in Approved/")

            for item in items:
                item_str = str(item)
                if item.is_dir():
                    if item_str not in self.processed_approvals:
                        self.log(f"📋 Found new approval: {item.name}")
                        self._process_approval(item)
                    else:
                        # Already processed, skip
                        pass
        except Exception as e:
            self.log(f"⚠️ Error in _poll_approvals: {e}")
            import traceback
            self.log(f"   Traceback: {traceback.format_exc()}")

    def on_created(self, event):
        """Handle new approval folder creation (if using watchdog)."""
        if event.is_directory:
            approval_folder = Path(event.src_path)
            self._process_approval(approval_folder)

    def _process_approval(self, approval_folder: Path):
        """
        Process an approved action folder.

        1. Read action_payload.json
        2. Determine action type
        3. Execute via appropriate MCP server
        4. Log results
        5. Move to Done/
        """
        self.log(f"🔧 _process_approval called: {approval_folder.name}")
        self.log(f"   Full path: {approval_folder.absolute()}")
        try:
            # Check if already processed
            if str(approval_folder) in self.processed_approvals:
                self.log(f"   ⏭️ Already processed, skipping")
                return

            self.log(f"📋 Processing: {approval_folder.name}")

            # Read action payload
            payload_file = approval_folder / "action_payload.json"

            if not payload_file.exists():
                self.log(f"⚠️ No action_payload.json in {approval_folder.name}")
                self._move_to_failed(approval_folder, "Missing action_payload.json")
                return

            try:
                with open(payload_file, 'r', encoding='utf-8') as f:
                    payload_data = json.load(f)
            except json.JSONDecodeError as e:
                self.log(f"⚠️ Invalid JSON in {approval_folder.name}/action_payload.json: {e}")
                self._move_to_failed(approval_folder, f"Invalid JSON: {e}")
                return
            except Exception as e:
                self.log(f"⚠️ Error reading payload: {e}")
                self._move_to_failed(approval_folder, f"Error reading payload: {e}")
                return

            action_type = payload_data.get('action_type')
            action_id = payload_data.get('action_id')

            if not action_type:
                self.log(f"⚠️ No action_type in payload for {approval_folder.name}")
                self._move_to_failed(approval_folder, "Missing action_type in payload")
                return

            # Log attempt
            self.audit_logger.log_attempt(action_type, action_id, {
                'approval_folder': str(approval_folder)
            })

            # Execute action
            start_time = time.time()
            result = self._execute_action(action_type, payload_data)
            duration = time.time() - start_time

            # Log result
            if result.get('success'):
                self.audit_logger.log_success(action_type, action_id, duration, result)
                self.log(f"✅ Success: {action_id} ({duration:.2f}s)")
            else:
                self.audit_logger.log_failure(action_type, action_id, result.get('error', 'Unknown error'), result)
                self.log(f"❌ Failed: {action_id} – {result.get('error')}")

            # Write execution results to approval folder
            self._write_execution_result(approval_folder, result, duration)

            # Move to Done
            self._move_to_done(approval_folder)

            # Mark as processed
            self.processed_approvals.add(str(approval_folder))

        except Exception as e:
            self.log(f"💥 Error processing approval: {e}")
            import traceback
            self.log(f"📋 Traceback:\n{traceback.format_exc()}")
            # Move to failed folder so we don't keep retrying
            self._move_to_failed(approval_folder, str(e))
            # Mark as processed
            self.processed_approvals.add(str(approval_folder))

    def _execute_action(self, action_type: str, payload_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute action via appropriate MCP server.

        Args:
            action_type: Type of action (e.g., "EMAIL-SEND")
            payload_data: Full payload data dictionary

        Returns:
            Execution result dictionary
        """
        # Get MCP server for this action type
        mcp_server = self.mcp_servers.get(action_type)

        if not mcp_server:
            return {
                'success': False,
                'error': f'No MCP server registered for action type: {action_type}'
            }

        # Extract payload (the actual action data)
        payload = payload_data.get('payload', {})

        # Execute via MCP server
        try:
            if action_type == 'EMAIL-SEND':
                result = mcp_server.send_email(payload)
            elif action_type == 'LINKEDIN-POST':
                result = mcp_server.post_to_linkedin(payload)
            else:
                # Fallback for unknown action types
                result = mcp_server.send_email(payload)

            return result

        except Exception as e:
            return {
                'success': False,
                'error': f'MCP server error: {str(e)}'
            }

    def _write_execution_result(self, approval_folder: Path, result: Dict[str, Any], duration: float):
        """
        Write execution result to approval folder.

        Creates execution_result.json with the outcome.
        """
        result_file = approval_folder / "execution_result.json"

        execution_result = {
            'executed_at': datetime.now().isoformat(),
            'duration_seconds': round(duration, 3),
            'success': result.get('success', False),
            'result': result
        }

        try:
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(execution_result, f, indent=2)
        except Exception as e:
            self.log(f"⚠️ Could not write execution result: {e}")

    def _move_to_done(self, approval_folder: Path):
        """
        Move processed approval folder to Done/.

        Args:
            approval_folder: Path to approval folder
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            new_name = f"{timestamp}_{approval_folder.name}"
            new_path = self.done_path / new_name

            shutil.move(str(approval_folder), str(new_path))

            self.log(f"📦 Moved to Done: {new_name}")

        except Exception as e:
            self.log(f"⚠️ Could not move to Done: {e}")

    def _move_to_failed(self, approval_folder: Path, reason: str):
        """
        Move failed approval folder to Rejected/.

        Args:
            approval_folder: Path to approval folder
            reason: Reason for failure
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            new_name = f"{timestamp}_{approval_folder.name}"
            new_path = self.rejected_path / new_name

            # Create failure reason file
            reason_file = approval_folder / "failure_reason.txt"
            try:
                with open(reason_file, 'w', encoding='utf-8') as f:
                    f.write(f"Failed: {reason}\n")
                    f.write(f"Timestamp: {datetime.now().isoformat()}\n")
            except:
                pass

            shutil.move(str(approval_folder), str(new_path))

            self.log(f"❌ Moved to Rejected: {new_name} (Reason: {reason})")

        except Exception as e:
            self.log(f"⚠️ Could not move to Rejected: {e}")


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================
def main():
    """Main entry point for approval executor."""
    import argparse

    parser = argparse.ArgumentParser(description='Approval Executor – Execute approved actions')
    parser.add_argument('--poll-interval', type=int, default=30, help='Poll interval in seconds')
    parser.add_argument('--once', action='store_true', help='Process once and exit')

    args = parser.parse_args()

    executor = ApprovalExecutor(poll_interval=args.poll_interval)

    if args.once:
        print("Processing once...")
        executor._process_existing_approvals()
        print("Done")
    else:
        print("Starting Approval Executor (press Ctrl+C to stop)")
        executor.start()


if __name__ == "__main__":
    main()
