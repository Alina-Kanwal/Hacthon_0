# ⏰ Scheduling Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Step 1: Configure Environment

```bash
# Edit .env
DEV_MODE=true
DRY_RUN=true
SCHEDULE_INTERVAL_MINUTES=1  # 1 minute for testing
```

### Step 2: Enable a Schedule

```bash
# Edit memory/Schedules/daily_vault_scan.json
# Set: "enabled": true
```

### Step 3: Start Approval Executor

```bash
run-approval-executor.bat
```

### Step 4: Watch Logs

```bash
# In another terminal
tail -f memory/Vault/Logs/2026-03-03.jsonl
```

**That's it!** The scheduler will now run every minute and execute enabled schedules.

---

## 📋 Available Schedules

### 1. Daily Vault Scan
**File:** `memory/Schedules/daily_vault_scan.json`

**What it does:** Scans memory/Needs_Action/ for items older than 7 days and creates reminder Plan.md files.

**When:** Daily at 09:00

**Enable:**
```json
{
  "enabled": true,
  "schedule_type": "daily",
  "time": "09:00"
}
```

### 2. Proactive LinkedIn Post
**File:** `memory/Schedules/proactive_linkedin_post.json`

**What it does:** Generates LinkedIn content when no recent activity detected.

**When:** Every 2 days (configurable)

**Enable:**
```json
{
  "enabled": true,
  "schedule_type": "interval",
  "interval_minutes": 2880
}
```

### 3. Monday Morning CEO Briefing
**File:** `memory/Schedules/morning_ceo_briefing.json`

**What it does:** Generates weekly briefing document for Monday morning meetings.

**When:** Every Monday at 08:00

**Enable:**
```json
{
  "enabled": true,
  "schedule_type": "weekly",
  "day_of_week": 0,
  "time": "08:00"
}
```

---

## 🎯 Common Tasks

### Test Schedule Immediately (1-Minute Interval)

```json
{
  "schedule_id": "daily_vault_scan",
  "schedule_type": "interval",
  "interval_minutes": 1,
  "enabled": true
}
```

### Run Every Hour

```json
{
  "schedule_type": "interval",
  "interval_minutes": 60
}
```

### Run at Specific Time Daily

```json
{
  "schedule_type": "daily",
  "time": "17:00"  // 5pm
}
```

### Run Every Monday at 9am

```json
{
  "schedule_type": "weekly",
  "day_of_week": 0,  // 0=Monday
  "time": "09:00"
}
```

### Run Every Friday at 5pm

```json
{
  "schedule_type": "weekly",
  "day_of_week": 4,  // 4=Friday
  "time": "17:00"
}
```

---

## 🔍 Schedule Config Reference

```json
{
  "schedule_id": "unique_id",
  "name": "Human-Readable Name",
  "description": "What this schedule does",
  "schedule_type": "interval|daily|weekly|cron",
  "interval_minutes": 60,        // For interval type
  "time": "09:00",               // For daily/weekly (24h format)
  "day_of_week": 0,              // For weekly (0=Mon, 6=Sun)
  "enabled": true,               // true/false
  "task_type": "daily_vault_scan|proactive_linkedin_post|morning_ceo_briefing|custom",
  "parameters": {
    "key": "value"               // Task-specific parameters
  },
  "created": "2026-03-03",
  "created_by": "Digital FTE"
}
```

---

## 📊 Check Scheduler Status

```bash
# Run standalone
python orchestrator/scheduler.py

# Expected output:
# ✅ Task Scheduler initialized
#    Mode: DRY-RUN
#    Interval: 1 minutes
#    Loaded 3 schedules
# Health Check:
#   healthy: False
#   mode: DRY_RUN
#   schedules_loaded: 3
```

---

## 📝 View Audit Logs

```bash
# Today's logs
cat memory/Vault/Logs/2026-03-03.jsonl

# Pretty print with jq (if available)
cat memory/Vault/Logs/2026-03-03.jsonl | jq .

# Filter for scheduled triggers
cat memory/Vault/Logs/2026-03-03.jsonl | jq 'select(.action_type == "scheduled_trigger")'

# Filter for a specific schedule
cat memory/Vault/Logs/2026-03-03.jsonl | jq 'select(.target == "schedule:daily_vault_scan")'
```

---

## 🛡️ Safety First

### Always Start with DRY_RUN

```bash
# .env
DRY_RUN=true
DEV_MODE=true
```

### Test with Short Intervals

```json
{
  "interval_minutes": 1  // Test with 1 minute
}
```

### Verify in Logs

```bash
# Check that schedule triggered
cat memory/Vault/Logs/2026-03-03.jsonl | grep "scheduled_trigger"
```

### Then Enable Live Mode

```bash
# .env
DRY_RUN=false

# And use proper intervals
{
  "interval_minutes": 10080  // 1 week
}
```

---

## 🎨 Create Custom Schedule

### Step 1: Copy Template

```bash
cp memory/Schedules/daily_vault_scan.json memory/Schedules/my_custom_task.json
```

### Step 2: Edit Configuration

```json
{
  "schedule_id": "my_custom_task",
  "name": "My Custom Task",
  "description": "What this task does",
  "schedule_type": "daily",
  "time": "10:00",
  "enabled": false,  // Start disabled!
  "task_type": "custom",
  "parameters": {},
  "created": "2026-03-03",
  "created_by": "Your Name"
}
```

### Step 3: Implement Task Handler

Add to `orchestrator/scheduler.py`:

```python
elif task_type == 'my_custom_task':
    self._execute_my_custom_task(schedule_config)

def _execute_my_custom_task(self, schedule_config: Dict[str, Any]):
    """Execute my custom task."""
    self.log("⚙️ Executing: my_custom_task")

    if self.dry_run:
        self.log("   [DRY-RUN] Would execute custom task")
        return

    # Your task logic here
    # - Create Plan.md
    # - Generate report
    # - Send notifications (via HITL)
    # etc.

    self.log("   ✅ Custom task completed")
```

### Step 4: Test and Enable

```bash
# Test with DRY_RUN=true
# Verify in logs
# Then set enabled: true
```

---

## 🔧 Troubleshooting

### Schedule Not Executing

**Check:**
1. Is `"enabled": true` in schedule config?
2. Is schedule time reached?
3. Check scheduler logs for errors

**Fix:**
```bash
# Verify schedule loads
python orchestrator/scheduler.py

# Check logs
tail -f memory/Vault/Logs/2026-03-03.jsonl
```

### Schedule Executing Too Frequently

**Check:**
1. `interval_minutes` or `time` configuration
2. `SCHEDULE_INTERVAL_MINUTES` in .env

**Fix:**
```bash
# Increase check interval
# In .env: SCHEDULE_INTERVAL_MINUTES=120

# Or adjust schedule interval
# In schedule JSON: "interval_minutes": 10080  # 1 week
```

### Changes Not Taking Effect

**Fix:**
```bash
# Restart Approval Executor after changing:
# - .env file
# - Schedule config files
# - scheduler.py code
```

---

## 📖 Agent Skill Prompt Snippet

When Claude needs to reason about scheduling:

```
# Time-Aware Reasoning

Current time: 2026-03-03 14:30 (Tuesday)

Task: "Generate weekly sales report"

Reasoning:
1. Is this task periodic or time-sensitive? YES (weekly report)
2. Is there an existing schedule? Check memory/Schedules/
3. If no schedule exists:
   - Create schedule config: weekly_sales_report.json
   - Set: schedule_type=weekly, day_of_week=4 (Friday), time=17:00
   - Implement task handler in scheduler.py
   - Start with enabled=false
4. If schedule exists:
   - Check if should execute now
   - Execute or wait for next scheduled time

Reference: SKILL-schedule-aware-reasoning.md
```

---

## 🎯 Best Practices

1. **Start Disabled:** Always create schedules with `"enabled": false`
2. **Use DRY_RUN:** Test with `DRY_RUN=true` before live execution
3. **Log Everything:** All actions should log to Vault/Logs/
4. **HITL for External:** Never send emails/post without approval
5. **Idempotent:** Safe to run multiple times
6. **Graceful Failure:** Log errors and continue
7. **Timezone Aware:** All times in local server timezone
8. **Resource Limits:** Don't overload with simultaneous tasks

---

## ✅ Checklist

Before enabling a schedule in production:

- [ ] Tested with DRY_RUN=true
- [ ] Verified in logs
- [ ] Checked interval/timing is correct
- [ ] Confirmed task handler exists
- [ ] External actions use HITL
- [ ] Error handling in place
- [ ] Logs to Vault/Logs/
- [ ] Documented in SILVER_SCHEDULING_COMPLETE.md

---

**Need more details?** See `SILVER_SCHEDULING_COMPLETE.md` for comprehensive documentation.

---

*Quick Start Guide – Silver Tier Scheduling*
*Last Updated: 2026-03-03*
