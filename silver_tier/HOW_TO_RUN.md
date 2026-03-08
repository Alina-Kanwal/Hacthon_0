# 🚀 How to Run Silver Tier - Step by Step

## Prerequisites

First, install the required Python package for loading .env files:

```bash
pip install python-dotenv
```

## Step 0: Create .env File

Create a `.env` file in your `silver_tier` folder with these **minimum** settings for testing:

```bash
# LLM Configuration (for Ollama)
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=llama3.2

# Silver Tier: Modular Watchers
GMAIL_ENABLED=false
FILESYSTEM_ENABLED=true
FILESYSTEM_WATCH_PATH=memory/Watched_Folder
FILESYSTEM_PATTERNS=*.md,*.txt
FILESYSTEM_RECURSIVE=false

# Email MCP Server (NOT needed for DRY_RUN testing)
# SMTP_HOST=smtp.gmail.com
# SMTP_PORT=587
# SMTP_USER=your-email@gmail.com
# SMTP_PASS=your-app-password

# LinkedIn MCP Server (NOT needed for DRY_RUN testing)
# LINKEDIN_EMAIL=your-email@example.com
# LINKEDIN_PASSWORD=your-password

# Task Scheduler
SCHEDULE_INTERVAL_MINUTES=60

# SAFETY FLAGS - IMPORTANT FOR TESTING!
DEV_MODE=true
DRY_RUN=true

# Logging
LOG_LEVEL=INFO
LOG_DIR=memory/Logs
```

**Save as:** `C:\Users\a\Desktop\quarter_4\hackthon_zero_final\silver_tier\.env`

---

## Step 2: Create Required Directories

Run these commands in your terminal:

```bash
cd C:\Users\a\Desktop\quarter_4\hackthon_zero_final\silver_tier

# Create all required directories
mkdir -p memory/Inbox
mkdir -p memory/Watched_Folder
mkdir -p memory/Pending_Approval
mkdir -p memory/Approved
mkdir -p memory/Done
mkdir -p memory/Plans
mkdir -p memory/Schedules
mkdir -p memory/Vault/Logs
mkdir -p memory/Vault/Briefings
mkdir -p memory/Vault/Reports
```

---

## Step 3: Test Approval Executor

**Run this command:**

```bash
cd C:\Users\a\Desktop\quarter_4\hackthon_zero_final\silver_tier
python orchestrator/approval_executor.py
```

**Expected output:**
```
✅ Approval Executor initialized
   Mode: DRY-RUN
   Polling every: 30 seconds
   ✓ Email MCP Server initialized (DRY-RUN mode)
   ✓ LinkedIn MCP Server initialized (DRY-RUN mode)
   ✓ Task Scheduler initialized
▶️ Starting Approval Executor
✅ Task Scheduler running in background
   Mode: DRY-RUN
   Interval: 60 minutes
   Loaded 3 schedules
   ✓ Approval Executor running
   Watching: memory/Approved/
   Polling interval: 30 seconds
```

**Press Ctrl+C to stop.**

---

## Step 4: Test HITL Flow (Human-in-the-Loop)

### 4A. Create a Test Approval Request

**Open a NEW terminal** (keep approval_executor running in first terminal):

```bash
cd C:\Users\a\Desktop\quarter_4\hackthon_zero_final\silver_tier

# Create test approval folder
mkdir memory/Pending_Approval/TEST-EMAIL-001
```

**Create the 3 required files:**

```bash
# File 1: proposed_action.md
cat > memory/Pending_Approval/TEST-EMAIL-001/proposed_action.md << 'EOF'
# Proposed Action: Send Email

## What Will Happen
- Send email to test@example.com
- Subject: "Silver Tier Test"
- Body: "Testing HITL workflow"

## Risks
None - test email in DRY_RUN mode

## Safety Checks
✅ Valid email address
✅ No malicious content
✅ DRY_RUN mode enabled (no actual email sent)
EOF

# File 2: action_payload.json
cat > memory/Pending_Approval/TEST-EMAIL-001/action_payload.json << 'EOF'
{
  "to": "test@example.com",
  "subject": "Silver Tier Test",
  "body": "Testing HITL workflow"
}
EOF

# File 3: reasoning.md
cat > memory/Pending_Approval/TEST-EMAIL-001/reasoning.md << 'EOF'
This is a test of the HITL approval workflow for Silver Tier verification.
EOF
```

### 4B. Approve the Action

```bash
# Move from Pending to Approved
mv memory/Pending_Approval/TEST-EMAIL-001 memory/Approved/
```

### 4C. Watch the Execution

**In the first terminal** (where approval_executor is running), you should see:

```
[2026-03-04 10:30:15] 📧 Processing: TEST-EMAIL-001
[2026-03-04 10:30:15]   Action: Send Email
[2026-03-04 10:30:15]   To: test@example.com
[2026-03-04 10:30:15]   [DRY-RUN] Would send email
[2026-03-04 10:30:15]   Moving to Done...
[2026-03-04 10:30:15] ✅ Completed: TEST-EMAIL-001
```

### 4D. Verify Completion

```bash
# Check that folder moved to Done
ls memory/Done/
# Should see: TEST-EMAIL-001

# Check the audit log
cat memory/Vault/Logs/2026-03-04.jsonl
```

**Log entry should look like:**
```json
{"timestamp":"2026-03-04T10:30:15","action_type":"EMAIL-SEND","actor":"orchestrator","target":"test@example.com","parameters":{"to":"test@example.com","subject":"Silver Tier Test"},"approval_status":"approved","approved_by":"human","result":"[DRY-RUN] Would send email","dry_run":true}
```

---

## Step 5: Test LinkedIn Posting (Optional)

**Create LinkedIn approval request:**

```bash
# Create folder
mkdir memory/Pending_Approval/TEST-LINKEDIN-001

# Create files
cat > memory/Pending_Approval/TEST-LINKEDIN-001/proposed_action.md << 'EOF'
# Proposed Action: Post to LinkedIn

## Post Content
"Testing Digital FTE Silver Tier - LinkedIn automation #Test"

## Risks
⚠️ LinkedIn automation may violate ToS
✅ DRY_RUN mode - no actual post

## Safety Checks
✅ Post length OK (under 3000 chars)
✅ No malicious content
EOF

cat > memory/Pending_Approval/TEST-LINKEDIN-001/action_payload.json << 'EOF'
{
  "post_text": "Testing Digital FTE Silver Tier - LinkedIn automation #Test"
}
EOF

cat > memory/Pending_Approval/TEST-LINKEDIN-001/reasoning.md << 'EOF'
Testing LinkedIn MCP server integration.
EOF

# Approve
mv memory/Pending_Approval/TEST-LINKEDIN-001 memory/Approved/
```

**Watch approval_executor execute it.**

---

## Complete HITL Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    HITL WORKFLOW                            │
└─────────────────────────────────────────────────────────────┘

1. CLAUDE (Brain) creates approval request
   ↓
   Creates folder: memory/Pending_Approval/ACTION-ID/
   With 3 files:
   - proposed_action.md (what will happen, risks)
   - action_payload.json (exact data for execution)
   - reasoning.md (why this is needed)
   ↓
2. HUMAN (You) reviews the request
   ↓
   Reads proposed_action.md
   Checks risks and safety checks
   Reads reasoning.md
   ↓
3. HUMAN decides
   ↓
   If APPROVE: Move folder to memory/Approved/
   If REJECT: Move folder to memory/Rejected/
   ↓
4. APPROVAL EXECUTOR (monitoring Approved/ folder)
   ↓
   Detects new folder in Approved/
   Reads action_payload.json
   Executes action via MCP server
   Logs to memory/Vault/Logs/YYYY-MM-DD.jsonl
   Moves folder to memory/Done/ with timestamp prefix
   ↓
5. COMPLETE
```

---

## Quick Reference Commands

### Start Approval Executor
```bash
python orchestrator/approval_executor.py
```

### Start Filesystem Watcher
```bash
python watchers/run_watchers.py --fs
```

### Check Logs
```bash
# Today's log
cat memory/Vault/Logs/2026-03-04.jsonl

# All logs
ls memory/Vault/Logs/
```

### Check Status
```bash
# Pending approvals
ls memory/Pending_Approval/

# Approved but not yet executed
ls memory/Approved/

# Completed actions
ls memory/Done/

# Rejected actions
ls memory/Rejected/
```

---

## Troubleshooting

### Error: "No module named 'config'"

**Fix:** Already done! We renamed `mcp-servers` to `mcp_servers` and fixed imports.

### Error: "Missing required email configuration"

**Fix:** Set `DRY_RUN=true` in your `.env` file (already in the example above).

### Error: "AttributeError: '_io.BufferedWriter' object has no attribute 'buffer'"

**Fix:** Already fixed in `base_watcher.py`.

### Approval Executor not detecting Approved folders

**Check:**
1. Is approval_executor running?
2. Is folder in `memory/Approved/` (not Pending_Approval)?
3. Wait 30 seconds (polling interval)

### Nothing happens when I move to Approved/

**Check:**
1. Look at approval_executor terminal for errors
2. Check logs: `cat memory/Vault/Logs/2026-03-04.jsonl`
3. Verify folder has all 3 required files

---

## Next Steps After Testing

Once DRY_RUN works:

1. **Disable DRY_RUN** for live testing:
   ```bash
   # In .env
   DRY_RUN=false
   ```

2. **Add real credentials** (only if you want to actually send emails/post):
   ```bash
   # In .env
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=your-email@gmail.com
   SMTP_PASS=your-app-password
   ```

3. **Enable scheduler** (optional):
   ```bash
   # Edit memory/Schedules/daily_vault_scan.json
   # Set "enabled": true
   ```

---

## Summary

✅ **Minimum requirements to run:**
- `.env` file with `DRY_RUN=true` and `DEV_MODE=true`
- All required directories created
- Approval executor running

✅ **HITL Flow:**
1. Claude creates request in `Pending_Approval/`
2. You review and move to `Approved/`
3. Approval executor executes and moves to `Done/`
4. Action logged to `Vault/Logs/YYYY-MM-DD.jsonl`

✅ **DRY_RUN mode:**
- No actual emails sent
- No actual LinkedIn posts
- Full workflow tested safely
- Everything logged

**That's it!** You can now test the entire Silver Tier HITL system safely. 🚀
