#!/usr/bin/env python3
"""
Main Orchestrator – Gold Tier Task Monitor

Watches memory/Needs_Action/ for new tasks and processes them via Ralph Loop:
- Monitors /Needs_Action/ for new .md files
- Spawns Ralph Loop for each task
- Handles approval waiting states
- Resumes tasks after approval
- Updates dashboard after completion
- Runs continuously as background service

Integrates with approval_handler.py for HITL workflow.
"""

import os
import sys
import json
import time
import shutil
import signal
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass, asdict
import uuid

# Configure stdout for UTF-8 if possible (Windows compatibility)
try:
    sys.stdout.reconfigure(encoding='utf-8')
except AttributeError:
    # Python < 3.7 doesn't have reconfigure
    try:
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    except:
        pass  # Use default encoding

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment variables
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent / '.env'
    load_dotenv(env_path)
except ImportError:
    pass

from ralph_loop import RalphLoop, get_ralph_loop
from approval_handler import ApprovalHandler, get_approval_handler
from logging_middleware import log_action
from update_dashboard import update_dashboard
from direct_task_executor import DirectTaskExecutor


@dataclass
class TaskState:
    """State for a task being processed."""
    task_id: str
    task_file: str
    status: str  # pending, processing, waiting_approval, completed, failed
    created_at: str
    updated_at: str
    approval_id: Optional[str] = None
    messages: Optional[List[Dict[str, Any]]] = None
    iteration: int = 0
    ralph_result: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


class MainOrchestrator:
    """
    Gold Tier main orchestrator for task processing.

    Manages the complete task lifecycle:
    - Discover new tasks in /Needs_Action/
    - Process via Ralph Loop
    - Handle approval waiting
    - Resume after approval
    - Update dashboard
    """

    # Paths
    MEMORY_DIR = Path(os.getenv('MEMORY_DIR', 'memory'))
    NEEDS_ACTION_DIR = MEMORY_DIR / 'Needs_Action'
    DONE_DIR = MEMORY_DIR / 'Done'
    REJECTED_DIR = MEMORY_DIR / 'Rejected'
    PENDING_APPROVAL_DIR = MEMORY_DIR / 'Pending_Approval'
    STATE_DIR = MEMORY_DIR / '.orchestrator_state'

    # Check intervals
    TASK_CHECK_INTERVAL = int(os.getenv('TASK_CHECK_INTERVAL', '10'))  # seconds
    APPROVAL_CHECK_INTERVAL = int(os.getenv('APPROVAL_CHECK_INTERVAL', '30'))  # seconds
    DASHBOARD_UPDATE_INTERVAL = int(os.getenv('DASHBOARD_UPDATE_INTERVAL', '60'))  # seconds

    def __init__(self):
        """Initialize main orchestrator."""
        self.running = False
        self.ralph_loop = get_ralph_loop()
        self.approval_handler = get_approval_handler()
        self.direct_executor = DirectTaskExecutor()  # Windows fallback

        # Task state tracking
        self.active_tasks: Dict[str, TaskState] = {}
        self.processed_files: Set[str] = set()

        # Ensure directories exist
        for dir_path in [
            self.NEEDS_ACTION_DIR,
            self.DONE_DIR,
            self.REJECTED_DIR,
            self.PENDING_APPROVAL_DIR,
            self.STATE_DIR
        ]:
            dir_path.mkdir(parents=True, exist_ok=True)

        # Set up signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        # Load previous state
        self._load_state()

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        print(f"\n🛑 Main Orchestrator shutting down (signal {signum})...")
        self.running = False

    def log(self, message: str):
        """Log message with timestamp."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [ORCHESTRATOR] {message}")

    def _load_state(self):
        """Load previous orchestrator state."""
        state_file = self.STATE_DIR / 'active_tasks.json'
        if state_file.exists():
            try:
                with open(state_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for task_id, task_data in data.items():
                        self.active_tasks[task_id] = TaskState(**task_data)
                self.log(f"📥 Loaded state: {len(self.active_tasks)} active tasks")
            except Exception as e:
                self.log(f"⚠️  Failed to load state: {e}")

    def _save_state(self):
        """Save current orchestrator state."""
        state_file = self.STATE_DIR / 'active_tasks.json'
        try:
            data = {task_id: task.to_dict() for task_id, task in self.active_tasks.items()}
            with open(state_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            self.log(f"⚠️  Failed to save state: {e}")

    def _discover_tasks(self) -> List[Path]:
        """
        Discover new tasks in /Needs_Action/.

        Returns:
            List of task file paths
        """
        if not self.NEEDS_ACTION_DIR.exists():
            return []

        tasks = []

        for task_file in self.NEEDS_ACTION_DIR.glob('*.md'):
            # Skip if already processed
            if str(task_file) in self.processed_files:
                continue

            tasks.append(task_file)

        return tasks

    def _process_task(self, task_file: Path) -> bool:
        """
        Process a single task via Ralph Loop or Direct Executor.

        Args:
            task_file: Path to task file

        Returns:
            True if successful
        """
        # Generate task ID
        task_id = str(uuid.uuid4())[:8]

        # Read task description
        try:
            task_content = task_file.read_text(encoding='utf-8')
        except Exception as e:
            self.log(f"❌ Failed to read task file {task_file}: {e}")
            return False

        # Create task state
        task_state = TaskState(
            task_id=task_id,
            task_file=str(task_file),
            status='processing',
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat(),
            messages=None,
            iteration=0
        )

        self.active_tasks[task_id] = task_state
        self.processed_files.add(str(task_file))

        self.log(f"▶️  Processing task {task_id}: {task_file.name}")

        # Try Direct Executor first (Windows workaround - more reliable)
        try:
            self.log(f"[DIRECT] Using direct executor (Windows fix)")
            result = self.direct_executor.execute_task(task_file)

            if result.get('status') == 'success':
                # Task completed successfully
                task_state.status = 'completed'

                self.log(f"✅ Task {task_id} completed via direct executor")

                # Remove from active tasks
                del self.active_tasks[task_id]

                return True
            else:
                # Direct executor failed
                task_state.status = 'failed'

                # Move task file to Rejected
                rejected_file = self.REJECTED_DIR / task_file.name
                if task_file.exists():
                    shutil.move(str(task_file), str(rejected_file))

                self.log(f"❌ Task {task_id} failed: {result.get('message', 'Unknown error')}")

                # Remove from active tasks
                del self.active_tasks[task_id]

                return False

        except Exception as e:
            self.log(f"❌ Exception processing task {task_id}: {e}")

            # Move to Rejected
            if task_file.exists():
                rejected_file = self.REJECTED_DIR / task_file.name
                shutil.move(str(task_file), str(rejected_file))

            # Remove from active tasks
            if task_id in self.active_tasks:
                del self.active_tasks[task_id]

            return False

        finally:
            # Update state
            task_state.updated_at = datetime.now().isoformat()
            self._save_state()

    def _check_approvals(self):
        """Check for approval decisions and resume tasks."""
        # Get processed approvals from handler
        processed_approvals = self.approval_handler.check_approvals()

        for approval in processed_approvals:
            approval_id = approval['approval_id']
            decision = approval['decision']
            task_id = approval['task_id']

            # Find task waiting for this approval
            task_state = None
            for tid, state in self.active_tasks.items():
                if state.approval_id == approval_id:
                    task_state = state
                    break

            if not task_state:
                self.log(f"⚠️  No task found for approval {approval_id}")
                continue

            self.log(f"📋 Processing {decision} for task {task_id}: {approval_id}")

            if decision == 'approved':
                # Resume task from approval
                self._resume_task_from_approval(task_state, approval)
            elif decision in ['rejected', 'timeout']:
                # Handle rejected/timeout
                self._handle_task_rejection(task_state, approval)

    def _resume_task_from_approval(
        self,
        task_state: TaskState,
        approval: Dict[str, Any]
    ):
        """Resume task after approval is granted."""
        task_id = task_state.task_id
        approval_id = approval['approval_id']

        self.log(f"▶️  Resuming task {task_id} after approval {approval_id}")

        try:
            # Resume Ralph Loop
            result = self.ralph_loop.resume_from_approval(
                approval_id=approval_id,
                task_id=task_id,
                messages=task_state.messages,
                iteration=task_state.iteration
            )

            task_state.ralph_result = result

            # Check result
            if result.get('status') == 'waiting_approval':
                # Another approval needed (rare but possible)
                task_state.approval_id = result.get('approval_id')
                task_state.messages = result.get('messages')
                task_state.iteration = result.get('iteration', 0)

                self.log(f"⏸️  Task {task_id} waiting for another approval: {task_state.approval_id}")

            elif result.get('status') == 'success':
                # Task completed
                task_state.status = 'completed'

                # Move original task file to Done
                task_file = Path(task_state.task_file)
                if task_file.exists():
                    done_file = self.DONE_DIR / task_file.name
                    shutil.move(str(task_file), str(done_file))

                self.log(f"✅ Task {task_id} completed after approval")

                # Remove from active tasks
                del self.active_tasks[task_id]

            else:
                # Task failed
                task_state.status = 'failed'

                task_file = Path(task_state.task_file)
                if task_file.exists():
                    rejected_file = self.REJECTED_DIR / task_file.name
                    shutil.move(str(task_file), str(rejected_file))

                self.log(f"❌ Task {task_id} failed after approval")

                # Remove from active tasks
                del self.active_tasks[task_id]

        except Exception as e:
            self.log(f"❌ Exception resuming task {task_id}: {e}")

            # Move to Rejected
            task_file = Path(task_state.task_file)
            if task_file.exists():
                rejected_file = self.REJECTED_DIR / task_file.name
                shutil.move(str(task_file), str(rejected_file))

            # Remove from active tasks
            if task_id in self.active_tasks:
                del self.active_tasks[task_id]

        finally:
            # Update state
            if task_id in self.active_tasks:
                self.active_tasks[task_id].updated_at = datetime.now().isoformat()
            self._save_state()

    def _handle_task_rejection(
        self,
        task_state: TaskState,
        approval: Dict[str, Any]
    ):
        """Handle task rejection after approval denied/timeout."""
        task_id = task_state.task_id
        approval_id = approval['approval_id']
        decision = approval['decision']
        reason = approval.get('reason', 'No reason provided')

        self.log(f"❌ Task {task_id} {decision}: {reason}")

        # Update task state
        task_state.status = 'rejected'

        # Move original task file to Rejected
        task_file = Path(task_state.task_file)
        if task_file.exists():
            rejected_file = self.REJECTED_DIR / task_file.name
            shutil.move(str(task_file), str(rejected_file))

            # Add rejection reason to file
            reason_file = Path(rejected_file).parent / f"{rejected_file.stem}.reason.md"
            reason_file.write_text(f"# Rejection Reason\n\n{reason}", encoding='utf-8')

        # Remove from active tasks
        del self.active_tasks[task_id]

        # Update state
        self._save_state()

    def run_cycle(self):
        """Run one orchestrator cycle."""
        # Step 1: Discover new tasks
        new_tasks = self._discover_tasks()

        if new_tasks:
            self.log(f"📋 Discovered {len(new_tasks)} new task(s)")

            for task_file in new_tasks:
                self._process_task(task_file)

        # Step 2: Check for approvals
        self._check_approvals()

        # Step 3: Save state
        self._save_state()

    def start(self):
        """Start the orchestrator in a loop."""
        self.running = True
        self.log("▶️  Main Orchestrator starting...")
        self.log(f"   Task check interval: {self.TASK_CHECK_INTERVAL}s")
        self.log(f"   Approval check interval: {self.APPROVAL_CHECK_INTERVAL}s")
        self.log(f"   Dashboard update interval: {self.DASHBOARD_UPDATE_INTERVAL}s")

        last_dashboard_update = time.time()

        try:
            cycle_count = 0
            while self.running:
                cycle_count += 1

                # Run orchestrator cycle
                self.log(f"🔄 Cycle #{cycle_count}")
                self.run_cycle()

                # Update dashboard periodically
                if time.time() - last_dashboard_update >= self.DASHBOARD_UPDATE_INTERVAL:
                    self.log("📊 Updating dashboard...")
                    update_dashboard()
                    last_dashboard_update = time.time()

                # Wait for next cycle
                if self.running:
                    sleep_time = min(self.TASK_CHECK_INTERVAL, self.APPROVAL_CHECK_INTERVAL)
                    time.sleep(sleep_time)

        except KeyboardInterrupt:
            self.log("🛑 Main Orchestrator stopped by user")
        finally:
            self.log("📊 Final state:")
            self.log(f"   Active tasks: {len(self.active_tasks)}")
            for task_id, task_state in self.active_tasks.items():
                self.log(f"   {task_id}: {task_state.status}")

            # Save final state
            self._save_state()


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def start_orchestrator():
    """Start main orchestrator daemon."""
    orchestrator = MainOrchestrator()
    orchestrator.start()


def run_single_cycle():
    """Run a single orchestrator cycle (for testing)."""
    orchestrator = MainOrchestrator()
    orchestrator.run_cycle()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Main Orchestrator - Gold Tier")
    parser.add_argument("--once", action="store_true",
                       help="Run single cycle (for testing)")
    parser.add_argument("--interval", type=int, default=10,
                       help="Task check interval in seconds (default: 10)")

    args = parser.parse_args()

    if args.once:
        print("Running single orchestrator cycle...")
        orchestrator = MainOrchestrator()
        orchestrator.run_cycle()
        print("✅ Cycle complete")
    else:
        print("Starting Main Orchestrator daemon...")
        start_orchestrator()
