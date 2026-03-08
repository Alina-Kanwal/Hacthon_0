#!/usr/bin/env python3
"""
Task Scheduler – Silver Tier

Background scheduler for proactive/periodic operations.

Runs scheduled tasks at configurable intervals:
- Daily vault scans
- Proactive content generation
- CEO Briefing preparation
- Custom scheduled tasks

All external actions go through HITL approval.
"""

import os
import sys
import json
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
import threading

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

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from orchestrator.audit_logger import AuditLogger


class TaskScheduler:
    """
    Background task scheduler for Digital FTE.

    Runs in a separate thread, executing scheduled tasks at
    configured intervals. All external actions require HITL approval.

    Scheduled Tasks:
    - daily_vault_scan: Check /Needs_Action for old items
    - proactive_linkedin_post: Generate LinkedIn content drafts
    - morning_ceo_briefing: Prepare Monday morning briefing
    - custom_tasks: User-defined scheduled tasks

    Configuration:
        SCHEDULE_INTERVAL_MINUTES: How often to check schedules (default: 60)
        DEV_MODE: Enable dry-run mode (no actual actions)
        DRY_RUN: Test mode without side effects
    """

    def __init__(self, config: Dict[str, Any]):
        """Initialize the task scheduler."""
        # Configuration - READ FROM ENVIRONMENT DIRECTLY
        self.dev_mode = os.getenv('DEV_MODE', 'false').lower() == 'true'
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'
        # Read SCHEDULE_INTERVAL_MINUTES from environment
        env_interval = os.getenv('SCHEDULE_INTERVAL_MINUTES', '60')
        self.schedule_interval = int(config.get('schedule_interval_minutes', env_interval))

        self.log(f"🔧 DEBUG: SCHEDULE_INTERVAL_MINUTES env = {env_interval}")
        self.log(f"🔧 DEBUG: self.schedule_interval = {self.schedule_interval}")

        # Directories
        self.schedules_dir = Path(config.get('schedules_dir', 'memory/Schedules'))
        self.vault_logs_dir = Path(config.get('vault_logs_dir', 'memory/Vault/Logs'))
        self.needs_action_dir = Path('memory/Needs_Action')
        self.plans_dir = Path('memory/Plans')
        self.pending_approval_dir = Path('memory/Pending_Approval')
        self.done_dir = Path('memory/Done')
        self.logs_dir = Path('memory/Logs')

        # Ensure directories exist
        self.schedules_dir.mkdir(parents=True, exist_ok=True)
        self.vault_logs_dir.mkdir(parents=True, exist_ok=True)
        self.needs_action_dir.mkdir(parents=True, exist_ok=True)
        self.plans_dir.mkdir(parents=True, exist_ok=True)

        # Initialize audit logger
        self.audit_logger = AuditLogger()

        # Thread control
        self.is_running = False
        self._thread: Optional[threading.Thread] = None

        # Track last execution of each schedule
        self.last_executions: Dict[str, datetime] = {}

        # Load schedules
        self.schedules = self._load_schedules()

        self.log("✅ Task Scheduler initialized")
        self.log(f"   Mode: {'DRY-RUN' if self.dry_run else 'LIVE'}")
        self.log(f"   Check interval: {self.schedule_interval} minutes")
        self.log(f"   Schedules directory: {self.schedules_dir.absolute()}")
        self.log(f"   Loaded {len(self.schedules)} schedules")

    def log(self, message: str):
        """Log message with timestamp."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [SCHEDULER] {message}")

    def _load_schedules(self) -> Dict[str, Dict[str, Any]]:
        """Load schedule definitions from memory/Schedules/."""
        schedules = {}

        # Load JSON schedule files
        for schedule_file in self.schedules_dir.glob("*.json"):
            try:
                with open(schedule_file, 'r', encoding='utf-8') as f:
                    schedule_config = json.load(f)
                    schedule_id = schedule_config.get('schedule_id')

                    if schedule_id:
                        schedules[schedule_id] = schedule_config
                        self.log(f"   Loaded schedule: {schedule_id}")
            except Exception as e:
                self.log(f"   ⚠️ Could not load schedule {schedule_file.name}: {e}")

        return schedules

    def start(self) -> threading.Thread:
        """Start the scheduler in a background thread."""
        if self.is_running:
            self.log("⚠️ Scheduler already running")
            return self._thread

        self.is_running = True
        self._thread = threading.Thread(target=self._scheduler_loop, daemon=True, name="TaskScheduler")
        self._thread.start()

        self.log("▶️ Task Scheduler started in background thread")
        return self._thread

    def stop(self):
        """Stop the scheduler gracefully."""
        if not self.is_running:
            return

        self.log("🛑 Stopping Task Scheduler...")
        self.is_running = False

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)

        self.log("✅ Task Scheduler stopped")

    def _scheduler_loop(self):
        """Main scheduler loop - runs every schedule_interval."""
        self.log("🔄 Scheduler loop started")

        while self.is_running:
            try:
                self.log(f"🔍 Checking schedules... (total: {len(self.schedules)})")

                # Check each schedule
                for schedule_id, schedule_config in self.schedules.items():
                    enabled = schedule_config.get('enabled', False)
                    self.log(f"   Checking {schedule_id}: enabled={enabled}")

                    if enabled and self._should_execute(schedule_id, schedule_config):
                        self.log(f"   ✓ Executing {schedule_id}")
                        self._execute_schedule(schedule_id, schedule_config)
                    else:
                        if not enabled:
                            self.log(f"   ⊘ Skipping {schedule_id} (disabled)")

                # Sleep until next check (in seconds)
                sleep_seconds = self.schedule_interval * 60
                self.log(f"⏰ Sleeping for {sleep_seconds}s ({self.schedule_interval} minutes)...")
                time.sleep(sleep_seconds)

            except Exception as e:
                self.log(f"💥 Error in scheduler loop: {e}")
                import traceback
                self.log(f"📋 Traceback:\n{traceback.format_exc()}")

    def _should_execute(self, schedule_id: str, schedule_config: Dict[str, Any]) -> bool:
        """
        Check if a schedule should execute now.

        Args:
            schedule_id: Unique schedule identifier
            schedule_config: Schedule configuration

        Returns:
            True if schedule should execute now
        """
        schedule_type = schedule_config.get('schedule_type', 'interval')

        if schedule_type == 'interval':
            # Interval-based scheduling (every X hours/days)
            interval_minutes = schedule_config.get('interval_minutes', 60)
            last_execution = self.last_executions.get(schedule_id)

            if not last_execution:
                # Never executed before, should run if enabled
                return schedule_config.get('enabled', True)
            else:
                # Check if enough time has passed
                elapsed = (datetime.now() - last_execution).total_seconds() / 60
                return elapsed >= interval_minutes

        elif schedule_type == 'cron':
            # Cron-like scheduling (specific times)
            cron_expression = schedule_config.get('cron_expression', '')
            return self._matches_cron(cron_expression)

        elif schedule_type == 'daily':
            # Daily at specific time
            scheduled_time = schedule_config.get('time', '09:00')
            now = datetime.now()
            last_execution = self.last_executions.get(schedule_id)

            # Check if we're past the scheduled time today
            if last_execution:
                # Check if last execution was today
                if last_execution.date() == now.date():
                    return False  # Already ran today
            # Check if current time is past scheduled time
            scheduled_datetime = datetime.strptime(f"{now.date()} {scheduled_time}", "%Y-%m-%d %H:%M")
            return now >= scheduled_datetime

        elif schedule_type == 'weekly':
            # Weekly on specific day and time
            day_of_week = schedule_config.get('day_of_week', 'Monday')  # 0=Monday, 6=Sunday
            scheduled_time = schedule_config.get('time', '09:00')
            now = datetime.now()

            # Check if it's the right day and time
            if now.weekday() != day_of_week:
                return False

            scheduled_datetime = datetime.strptime(f"{now.date()} {scheduled_time}", "%Y-%m-%d %H:%M")
            return now >= scheduled_datetime

        return False

    def _matches_cron(self, cron_expression: str) -> bool:
        """Simple cron matching (simplified)."""
        # For now, return False - full cron parsing can be added later
        # TODO: Implement cron parsing or use schedule library
        return False

    def _execute_schedule(self, schedule_id: str, schedule_config: Dict[str, Any]):
        """Execute a scheduled task."""
        task_type = schedule_config.get('task_type')

        # Log scheduled trigger
        self._log_scheduled_trigger(schedule_id, task_type)

        # Execute task based on type
        if task_type == 'daily_vault_scan':
            self._execute_daily_vault_scan(schedule_config)
        elif task_type == 'proactive_linkedin_post':
            self._execute_proactive_linkedin_post(schedule_config)
        elif task_type == 'morning_ceo_briefing':
            self._execute_morning_ceo_briefing(schedule_config)
        elif task_type == 'custom':
            self._execute_custom_task(schedule_config)
        else:
            self.log(f"⚠️ Unknown task type: {task_type}")

        # Update last execution time
        self.last_executions[schedule_id] = datetime.now()

    def _log_scheduled_trigger(self, schedule_id: str, task_type: str):
        """Log that a scheduled task was triggered."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "action_type": "scheduled_trigger",
            "actor": "orchestrator",
            "target": f"schedule:{schedule_id}",
            "parameters": {
                "task_type": task_type,
                "schedule_id": schedule_id
            },
            "approval_status": "auto_approved",
            "approved_by": "system",
            "result": "triggered"
        }

        # Write to Vault/Logs (as per requirement)
        self._write_audit_log(log_entry)

        # Also write to memory/Logs/ for compatibility
        self.audit_logger.log({
            'level': 'INFO',
            'status': 'SUCCESS',
            'action_type': 'scheduled_trigger',
            'action_id': f"schedule-{schedule_id}",
            'details': {
                "task_type": task_type,
                "dry_run": self.dry_run
            }
        })

    def _write_audit_log(self, log_entry: Dict[str, Any]):
        """Write audit log entry to Vault/Logs/YYYY-MM-DD.jsonl."""
        timestamp = datetime.now().strftime("%Y-%m-%d")
        log_file = self.vault_logs_dir / f"{timestamp}.jsonl"

        try:
            # Ensure directory exists
            log_file.parent.mkdir(parents=True, exist_ok=True)

            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')

            self.log(f"   ✓ Logged to: {log_file.name}")
        except Exception as e:
            self.log(f"   ⚠️ Could not write audit log: {e}")

    def _execute_daily_vault_scan(self, schedule_config: Dict[str, Any]):
        """Execute daily vault scan - check for old items needing action."""
        self.log("📋 Executing: daily_vault_scan")

        # In DRY_RUN mode, just log and create a test marker
        if self.dry_run:
            self.log("   [DRY-RUN] Would scan for old items in Needs_Action/")
            # Create a marker file to prove execution
            marker_file = self.vault_logs_dir / f"schedule_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            try:
                with open(marker_file, 'w') as f:
                    f.write(f"daily_vault_scan executed at {datetime.now().isoformat()}\n")
                    f.write(f"Mode: DRY_RUN\n")
                self.log(f"   Created marker: {marker_file.name}")
            except Exception as e:
                self.log(f"   Could not create marker: {e}")
            return

        # Check /Needs_Action for old items
        old_items_threshold_days = schedule_config.get('old_items_threshold_days', 7)
        cutoff_date = datetime.now() - timedelta(days=old_items_threshold_days)

        old_items = []
        for item_file in self.needs_action_dir.glob("*.md"):
            # Get file modification time
            mtime = datetime.fromtimestamp(item_file.stat().st_mtime)

            if mtime < cutoff_date:
                old_items.append({
                    'file': item_file.name,
                    'age_days': (datetime.now() - mtime).days,
                    'path': str(item_file)
                })

        if old_items:
            self.log(f"   Found {len(old_items)} old items (>{old_items_threshold_days} days)")

            # Create Plan.md for follow-up
            for item in old_items:
                self._create_reminder_plan(item, schedule_config)

        else:
            self.log("   No old items found")

    def _execute_proactive_linkedin_post(self, schedule_config: Dict[str, Any]):
        """Execute proactive LinkedIn post generation."""
        self.log("💼 Executing: proactive_linkedin_post")

        if self.dry_run:
            self.log("   [DRY-RUN] Would create LinkedIn post draft")
            return

        # Check if recent LinkedIn activity
        # (in a real system, would check logs or database)
        recent_activity = self._check_recent_linkedin_activity()

        if not recent_activity:
            self.log("   No recent LinkedIn activity - creating draft")

            # Create Plan.md for LinkedIn post
            plan_content = self._generate_linkedin_post_plan()

            # Write plan
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            plan_path = self.plans_dir / f"PLAN-{timestamp}-proactive-linkedin.md"
            plan_path.write_text(plan_content)

            self.log(f"   Created plan: {plan_path.name}")

    def _execute_morning_ceo_briefing(self, schedule_config: Dict[str, Any]):
        """Execute Monday morning CEO briefing preparation."""
        schedule_id = 'morning_ceo_briefing'
        self.log("📊 Executing: morning_ceo_briefing")

        # Check if already generated today
        last_execution = self.last_executions.get(schedule_id)
        today = datetime.now().date()

        if last_execution and last_execution.date() == today:
            self.log(f"   ⊘ Already generated today ({last_execution.strftime('%H:%M:%S')}) - skipping")
            return

        # Check if today is Monday (skip check in DEV_MODE for testing)
        if not self.dev_mode and datetime.now().weekday() != 0:  # 0=Monday
            self.log("   Not Monday - skipping (set DEV_MODE=true to test any day)")
            return

        # Check if a briefing already exists for today
        existing_briefings = list(Path("memory/Vault/Briefings").glob(f"*{datetime.now().strftime('%Y-%m-%d')}*CEO-Briefing.md"))
        if existing_briefings:
            self.log(f"   ⊘ Briefing already exists: {existing_briefings[0].name} - skipping")
            return

        if self.dry_run:
            self.log("   [DRY-RUN] Creating CEO briefing")
            # In DRY_RUN, still create the briefing for testing
            briefing_content = self._generate_ceo_briefing(dry_run=True)
        else:
            # Generate briefing from logs and done folder
            briefing_content = self._generate_ceo_briefing(dry_run=False)

        # Write briefing (use only date, not timestamp, for one per day)
        date_str = datetime.now().strftime("%Y-%m-%d")
        year_week = datetime.now().strftime("%Y-W%U")  # Year-Week format
        briefing_filename = f"{year_week}-{date_str}-CEO-Briefing.md"
        briefing_path = Path(f"memory/Vault/Briefings/{briefing_filename}")
        briefing_path.parent.mkdir(parents=True, exist_ok=True)

        briefing_path.write_text(briefing_content, encoding='utf-8')

        self.log(f"   ✓ Created briefing: {briefing_path.name}")

    def _execute_custom_task(self, schedule_config: Dict[str, Any]):
        """Execute custom scheduled task."""
        self.log(f"⚙️ Executing: custom task - {schedule_config.get('name')}")

        # Custom tasks have their own implementation
        # For now, just log

    def _check_recent_linkedin_activity(self) -> bool:
        """Check if there's recent LinkedIn activity."""
        # Placeholder - would check logs or database
        # For now, return False to trigger proactive posting
        return False

    def _create_reminder_plan(self, item: Dict[str, Any], schedule_config: Dict[str, Any]):
        """Create a Plan.md for following up on old items."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        slug = Path(item['path']).stem

        plan_content = f"""---
plan_id: "PLAN-{timestamp}-{slug}"
status: "draft"
created: "{datetime.now().isoformat()}"
created_by: "Digital FTE"
task_complexity: "low"
estimated_steps: 2
requires_approval: false
depends_on: []
tags: ["follow-up", "reminder"]
---

# Objective

Follow up on old item from Needs_Action.

## Context

Found item in Needs_Action folder that is {item['age_days']} days old.

## Success Criteria

- [ ] Item reviewed and resolved
- [ ] Either completed or moved to appropriate location

## Steps

### Step 1: Review Old Item
**Status:** ⏳ Pending

**Description:**
Review the old action notification.

**Actions:**
- [ ] Read: {item['path']}
- [ ] Determine if still relevant
- [ ] Decide on action

**Expected Output:**
Understanding of item status

---

### Step 2: Take Action
**Status:** ⏳ Pending

**Description:**
Complete, defer, or archive the item.

**Actions:**
- [ ] Complete task if relevant
- [ ] Or move to Rejected if not relevant
- [ ] Or create follow-up task if needed

**Expected Output:**
Item resolved

---

## Notes

Auto-generated by daily vault scan on {datetime.now().strftime("%Y-%m-%d")}.
"""

        plan_path = self.plans_dir / f"PLAN-{timestamp}-{slug}-followup.md"
        plan_path.write_text(plan_content)

        self.log(f"   Created reminder plan: {plan_path.name}")

    def _generate_linkedin_post_plan(self) -> str:
        """Generate Plan.md for proactive LinkedIn post."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        return f"""---
plan_id: "PLAN-{timestamp}-proactive-linkedin"
status: "draft"
created: "{datetime.now().isoformat()}"
created_by: "Digital FTE"
task_complexity: "medium"
estimated_steps: 3
requires_approval: true
approval_type: "human"
depends_on: []
tags: ["linkedin", "proactive", "sales"]
---

# Objective

Generate and publish proactive LinkedIn content to engage network and generate leads.

## Context

No recent LinkedIn activity detected. Proactive content generation to maintain presence and engage prospects.

## Success Criteria

- [ ] LinkedIn post content created
- [ ] Post approved by human
- [ ] Post published to LinkedIn
- [ ] Engagement tracked

## Steps

### Step 1: Generate Content Ideas
**Status:** ⏳ Pending

**Description:**
Generate relevant content ideas based on company achievements and industry trends.

**Actions:**
- [ ] Review recent company wins
- [ ] Research industry topics
- [ ] Select content theme
- [ ] Draft key message

**Expected Output:**
Content concept and theme

---

### Step 2: Create HITL Approval Request
**Status:** ⏳ Pending

**Description:**
Create approval request for LinkedIn post.

**Actions:**
- [ ] Create folder: pending_LINKEDIN-POST_{timestamp}/
- [ ] Write proposed_action.md
- [ ] Write action_payload.json
- [ ] Write reasoning.md

**Expected Output:**
Approval request folder with 3 files

---

### Step 3: Execute Post (After Approval)
**Status:** ⏳ Pending

**Description:**
After human approval, post to LinkedIn.

**Actions:**
- [ ] Monitor memory/Approved/
- [ ] Detect approval
- [ ] LinkedIn MCP Server posts content
- [ ] Capture post URL
- [ ] Log results

**Expected Output:**
LinkedIn post published and logged

---

## Approval Required

**Requires Approval:** Yes

**Approver:** Human
**Approval Type:** HITL

---

## Timeline

| Step | Estimate | Actual | Notes |
|------|----------|--------|-------|
| Step 1 | 30 min | | Generate content |
| Step 2 | 10 min | | Create approval |
| Step 3 | 5 min | | Execute post |
| **Total** | **45 min** | | |

---

*Auto-generated by proactive_linkedin_post scheduler*
"""

    def _generate_ceo_briefing(self, dry_run: bool = False) -> str:
        """Generate Monday morning CEO briefing."""
        # In a real implementation, would read from logs and analyze
        # For now, return template

        year_week = datetime.now().strftime("%Y-W%U")
        monday_date = datetime.now().strftime("%Y-%m-%d")
        current_day = datetime.now().strftime("%A")

        dry_run_note = "\n⚠️ **[DRY-RUN MODE]** This is a test briefing generated in DRY_RUN mode.\n" if dry_run else ""

        return f"""# Monday Morning CEO Briefing – Week of {monday_date}

**Generated:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} ({current_day})
**Prepared by:** Digital FTE
{dry_run_note}---

## Executive Summary

This briefing provides an overview of last week's activities and key metrics for the Monday morning CEO meeting.

---

## Last Week's Key Metrics

### 📊 Task Processing

*To be populated from analytics.json*

---

## 📧 Communications

### Emails Sent
*To be populated from audit logs*

### LinkedIn Posts
*To be populated from audit logs*

---

## 💼 Business Development

### New Leads
*To be populated from CRM or other sources*

### Opportunities in Pipeline
*To be populated from sales team*

---

## 🚨 Items Requiring Attention

### High Priority
*Items from memory/Needs_Action/ requiring review*

### Medium Priority
*Items from memory/Plans/ in progress*

---

## This Week's Focus Areas

Based on current priorities, focus on:
1. *Priority 1*
2. *Priority 2*
3. *Priority 3*

---

## Action Items for CEO

- [ ] Review and approve pending items
- [ ] Provide strategic direction
- [ ] Approve upcoming communications
- [ ] Other action items

---

## Notes

*This briefing was auto-generated by the Digital FTE scheduler.*
*For questions or clarifications, consult the full Dashboard or analytics logs.*

---

*Monday Morning CEO Briefing – Digital FTE*
*Week: {year_week}*
*Generated on: {current_day} {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}*
"""

    def health_check(self) -> Dict[str, Any]:
        """Health check for scheduler."""
        return {
            'healthy': self.is_running,
            'mode': 'DRY_RUN' if self.dry_run else 'LIVE',
            'schedules_loaded': len(self.schedules),
            'last_check': datetime.now().isoformat() if self.is_running else None
        }


# ============================================================================
# FOR TESTING: Run scheduler directly
# ============================================================================
if __name__ == "__main__":
    import sys

    print("Task Scheduler – Test Mode")
    print("=" * 70)
    print()

    config = {
        'dev_mode': os.getenv('DEV_MODE', 'true'),
        'dry_run': os.getenv('DRY_RUN', 'true'),
        'schedule_interval_minutes': int(os.getenv('SCHEDULE_INTERVAL_MINUTES', '60'))
    }

    scheduler = TaskScheduler(config)

    print("Health Check:")
    health = scheduler.health_check()
    for key, value in health.items():
        print(f"  {key}: {value}")

    print()
    print("Scheduler is ready to run with Approval Executor.")
    print()
    print("Usage:")
    print("  python orchestrator/scheduler.py")
    print("  OR")
    print("  Run via Approval Executor (will auto-start scheduler)")
