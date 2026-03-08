# Main Orchestrator Integration – Ralph Loop

## File: orchestrator/approval_executor.py (or create main_orchestrator.py)

### OPTION 1: Update existing approval_executor.py

**ADD after line 52 (after other imports):**
```python
# Gold Tier: Ralph Loop integration
from ralph_loop import RalphLoop, run_ralph_loop
```

**ADD new method to ApprovalExecutor class:**
```python
def process_needs_action_task(self, task_file: Path) -> Dict[str, Any]:
    """
    Process a task in Needs_Action/ using Ralph Loop.

    This is called when a watcher detects a new file in Needs_Action/.
    The Ralph Loop autonomously executes the task using Ollama.

    Args:
        task_file: Path to the task file

    Returns:
        Result dictionary from Ralph Loop
    """
    self.log(f"🤖 Processing task with Ralph Loop: {task_file.name}")

    try:
        # Read task content
        task_content = task_file.read_text(encoding='utf-8')

        # Extract task description (first line or heading)
        task_description = task_content.split('\n')[0]
        if task_description.startswith('#'):
            task_description = task_description[1:].strip()

        # Build initial files list
        initial_files = [str(task_file)]

        # Add related files if mentioned in task
        # (This could be enhanced to parse file references)

        # Generate task ID from filename
        task_id = task_file.stem

        # Run Ralph Loop
        self.log(f"   Starting Ralph Loop for task: {task_id}")

        result = run_ralph_loop(
            task_description=task_description,
            initial_files=initial_files,
            task_id=task_id
        )

        # Log result
        duration = result.get('duration_seconds', 0)
        self.log(f"   Ralph Loop complete: {result['status']} ({duration:.2f}s)")

        # Update task processing log
        log_task_processing(
            task_id=task_id,
            task_type="ralph_loop",
            source="needs_action",
            result=result['status'],
            routing_decision=result['status'],
            duration_seconds=duration,
            priority=5  # Default priority
        )

        return result

    except Exception as e:
        self.log(f"   ❌ Error in Ralph Loop: {e}")

        # Move to Rejected on error
        try:
            rejected_path = self.rejected_dir / task_file.name
            shutil.move(str(task_file), str(rejected_path))
            self.log(f"   Moved to Rejected/: {rejected_path.name}")
        except Exception as e2:
            self.log(f"   Failed to move to Rejected/: {e2}")

        return {
            "status": "error",
            "message": str(e),
            "task_file": str(task_file)
        }
```

---

### OPTION 2: Create new main_orchestrator.py (Recommended)

**Create new file: orchestrator/main_orchestrator.py**

```python
#!/usr/bin/env python3
"""
Main Orchestrator – Gold Tier

Integrates Ralph Loop with watchers for autonomous task processing.
Monitors Needs_Action/ folder and processes tasks with Ollama.
"""

import os
import sys
import time
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

# Load environment variables
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent / '.env'
    load_dotenv(env_path)
except ImportError:
    pass

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
except ImportError:
    print("⚠️ 'watchdog' package not installed")
    print("   Install: pip install watchdog")
    sys.exit(1)

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from ralph_loop import RalphLoop, run_ralph_loop
from logging_middleware import log_action, log_task_processing


class MainOrchestrator(FileSystemEventHandler):
    """
    Main orchestrator for autonomous task processing.

    Monitors memory/Needs_Action/ for new tasks and processes them
    using the Ralph Loop (Ollama-powered autonomous execution).
    """

    def __init__(self,
                 needs_action_path: str = "memory/Needs_Action",
                 poll_interval: int = 30):
        """
        Initialize Main Orchestrator.

        Args:
            needs_action_path: Path to Needs_Action folder
            poll_interval: Seconds between polling checks
        """
        self.needs_action_path = Path(needs_action_path)
        self.poll_interval = poll_interval

        # Memory directories
        self.memory_dir = Path(os.getenv('MEMORY_DIR', 'memory'))
        self.done_dir = self.memory_dir / 'Done'
        self.rejected_dir = self.memory_dir / 'Rejected'

        # Ensure directories exist
        for dir_path in [self.needs_action_path, self.done_dir, self.rejected_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)

        # Ralph Loop instance
        self.ralph = RalphLoop()

        # Track processed tasks
        self.processed_tasks: set = set()

        # Statistics
        self.stats = {
            'tasks_processed': 0,
            'tasks_succeeded': 0,
            'tasks_failed': 0,
            'tasks_incomplete': 0,
            'total_iterations': 0,
            'total_duration': 0.0
        }

        self.log("✅ Main Orchestrator initialized")
        self.log(f"   Monitoring: {self.needs_action_path}")
        self.log(f"   Poll interval: {self.poll_interval}s")

    def log(self, message: str):
        """Log message with timestamp."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [MAIN-ORCHESTRATOR] {message}")

    def start(self):
        """Start the main orchestrator in a blocking loop."""
        self.log("▶️ Starting Main Orchestrator")

        # Process existing tasks on startup
        self.log("🔍 Checking for existing tasks...")
        self._process_existing_tasks()

        # Start polling loop
        self.log(f"🔄 Starting polling loop (interval: {self.poll_interval}s)")
        self.log(f"   Watching: {self.needs_action_path.absolute()}")

        try:
            poll_count = 0
            while True:
                poll_count += 1
                if poll_count % 10 == 0:  # Log every 10 polls
                    self.log(f"💓 Polling... (check #{poll_count})")
                    self._log_stats()

                try:
                    self._poll_needs_action()
                except Exception as e:
                    self.log(f"⚠️ Error during poll: {e}")

                time.sleep(self.poll_interval)

        except KeyboardInterrupt:
            self.log("🛑 Stopping Main Orchestrator")
            self._log_stats()

    def _process_existing_tasks(self):
        """Process any tasks that already exist in Needs_Action/."""
        tasks = list(self.needs_action_path.glob('*.md'))
        self.log(f"📁 Found {len(tasks)} existing task(s)")

        for task_file in tasks:
            self._process_task(task_file)

    def _poll_needs_action(self):
        """Poll for new tasks in Needs_Action/."""
        try:
            tasks = list(self.needs_action_path.glob('*.md'))

            for task_file in tasks:
                task_str = str(task_file)
                if task_str not in self.processed_tasks:
                    self.log(f"📋 Found new task: {task_file.name}")
                    self._process_task(task_file)

        except Exception as e:
            self.log(f"⚠️ Error in _poll_needs_action: {e}")

    def on_created(self, event):
        """Handle new task file creation (if using watchdog)."""
        if event.src_path.endswith('.md'):
            task_file = Path(event.src_path)
            self._process_task(task_file)

    def _process_task(self, task_file: Path):
        """
        Process a task file using Ralph Loop.

        Args:
            task_file: Path to the task file
        """
        task_start = time.time()

        # Mark as processed
        self.processed_tasks.add(str(task_file))

        try:
            self.log(f"🤖 Processing: {task_file.name}")

            # Read task content
            task_content = task_file.read_text(encoding='utf-8')

            # Extract task description
            lines = task_content.split('\n')
            task_description = lines[0]
            if task_description.startswith('#'):
                task_description = task_description[1:].strip()

            # Build initial files list
            initial_files = [str(task_file)]

            # Add context files if they exist
            # (Could be enhanced to parse file references)

            # Generate task ID
            task_id = task_file.stem

            # Run Ralph Loop
            self.log(f"   ▶️ Starting Ralph Loop...")

            result = self.ralph.run_ralph_loop(
                task_description=task_description,
                initial_files=initial_files,
                task_id=task_id
            )

            # Update statistics
            duration = time.time() - task_start
            self.stats['tasks_processed'] += 1
            self.stats['total_iterations'] += result.get('iterations', 0)
            self.stats['total_duration'] += duration

            status = result['status']
            if status == 'success':
                self.stats['tasks_succeeded'] += 1
                self.log(f"   ✅ Task succeeded: {result['message']}")
            elif status == 'failed':
                self.stats['tasks_failed'] += 1
                self.log(f"   ❌ Task failed: {result['message']}")
            elif status == 'incomplete':
                self.stats['tasks_incomplete'] += 1
                self.log(f"   ⚠️ Task incomplete: {result['message']}")
            else:
                self.log(f"   ❓ Task status: {status} - {result['message']}")

            # Log to analytics
            log_task_processing(
                task_id=task_id,
                task_type="autonomous",
                source="needs_action",
                result=status,
                routing_decision=status,
                duration_seconds=duration,
                priority=5
            )

            # Log Ralph Loop completion
            log_action(
                "main_orchestrator_task_complete",
                {
                    "task_id": task_id,
                    "task_file": str(task_file),
                    "status": status,
                    "iterations": result.get('iterations', 0),
                    "duration_seconds": duration
                },
                result=status,
                duration_seconds=duration
            )

        except Exception as e:
            duration = time.time() - task_start
            self.log(f"   ❌ Error processing task: {e}")

            # Move to Rejected on error
            try:
                rejected_path = self.rejected_dir / task_file.name
                shutil.move(str(task_file), str(rejected_path))
                self.log(f"   Moved to Rejected/: {rejected_path.name}")

                log_action(
                    "main_orchestrator_error",
                    {
                        "task_file": str(task_file),
                        "error": str(e)
                    },
                    result="failure",
                    duration_seconds=duration
                )
            except Exception as e2:
                self.log(f"   Failed to move to Rejected/: {e2}")

    def _log_stats(self):
        """Log current statistics."""
        self.log(f"📊 Stats: {self.stats['tasks_processed']} processed | "
                f"{self.stats['tasks_succeeded']} succeeded | "
                f"{self.stats['tasks_failed']} failed | "
                f"{self.stats['tasks_incomplete']} incomplete | "
                f"Avg {self.stats['total_iterations']/max(self.stats['tasks_processed'],1):.1f} iterations")


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def start_main_orchestrator():
    """Start the main orchestrator."""
    orchestrator = MainOrchestrator()
    orchestrator.start()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Main Orchestrator - Gold Tier")
    parser.add_argument("--poll-interval", type=int, default=30,
                       help="Polling interval in seconds (default: 30)")
    args = parser.parse_args()

    print("=" * 70)
    print("Main Orchestrator - Gold Tier")
    print("Autonomous task processing with Ollama brain")
    print("=" * 70)

    orchestrator = MainOrchestrator(poll_interval=args.poll_interval)
    orchestrator.start()
```

---

## Integration Diff Summary

### Changes to orchestrator/approval_executor.py

```diff
# Around line 52, add imports:
+ # Gold Tier: Ralph Loop integration
+ from ralph_loop import RalphLoop, run_ralph_loop

# In ApprovalExecutor.__init__, add Ralph Loop instance:
+ # Ralph Loop for autonomous task processing
+ self.ralph = RalphLoop()

# Add new method to ApprovalExecutor class:
+ def process_needs_action_task(self, task_file: Path) -> Dict[str, Any]:
+     """Process a task in Needs_Action/ using Ralph Loop."""
+     # (Full method shown above in OPTION 1)
```

---

## Testing Commands

### Test 1: Direct Ralph Loop
```bash
# Test Ralph Loop directly
python ralph_loop.py --task "Create a test report" --files memory/Needs_Action/test.md
```

### Test 2: Main Orchestrator
```bash
# Start main orchestrator
python orchestrator/main_orchestrator.py

# In another terminal, drop a task file:
echo "# Test Task: Analyze the Dashboard and create a summary" > memory/Needs_Action/test_dashboard.md

# Watch the processing
```

### Test 3: Integration with Existing System
```bash
# Terminal 1: Start approval executor (existing)
python orchestrator/approval_executor.py

# Terminal 2: Start main orchestrator (new)
python orchestrator/main_orchestrator.py

# Terminal 3: Create task
echo "# Complex task: Send email to john@example.com about Q1 report" > memory/Needs_Action/email_john.md

# Watch both terminals
```

---

## Summary

| File | Change | Type |
|------|--------|------|
| `tool_definitions.py` | NEW | Tool schemas for Ollama |
| `ralph_loop.py` | NEW | Core autonomous loop |
| `orchestrator/main_orchestrator.py` | NEW | Main orchestrator (recommended) |
| `orchestrator/approval_executor.py` | UPDATE | Add Ralph Loop integration |

---

**Status:** Core autonomous loop implementation complete
