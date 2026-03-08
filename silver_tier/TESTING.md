# Testing Guide – Bronze Tier Verification

This guide will help you verify that your Digital FTE Bronze tier is working correctly.

---

## Quick Test (5 Minutes)

### Step 1: Verify Ollama is Running

```bash
# Check if Ollama is accessible
curl http://localhost:11434/api/tags
```

**Expected Output:**
```json
{"models":[{"name":"llama3.2","modified_at":"...","size":...}]}
```

If you see `{"models":[]}` or an error, pull the model:
```bash
"C:\Users\a\AppData\Local\Programs\Ollama\ollama.exe" pull llama3.2
```

---

### Step 2: Install Dependencies

```bash
pip install watchdog openai python-dotenv requests
```

---

### Step 3: Start Ollama Server

Open **Terminal 1** and run:
```bash
"C:\Users\a\AppData\Local\Programs\Ollama\ollama.exe" serve
```

Keep this terminal open. You should see:
```
TIMEs ... INFO[...] Listening on [::]:11434
```

---

### Step 4: Start the Watcher

Open **Terminal 2** and run:
```bash
cd "C:\Users\a\Desktop\quarter_4\hackthon_zero_final"
python watcher.py
```

**Expected Output:**
```
============================================================
🤖 Digital FTE Watcher – Starting Up
============================================================
📁 Directory structure verified/created
✅ Ollama is running and accessible
⚠️ Email configuration not found in .env
   Gmail polling DISABLED
👀 Monitoring: memory\Inbox
📝 Logging to: memory\Logs
🧠 Brain: watcher.py
⌨️ Press Ctrl+C to stop
------------------------------------------------------------
```

---

### Step 5: Test File-Based Processing

You already have 3 test files in `memory/Inbox/`. The watcher should detect them automatically!

**Watch the watcher terminal – you should see:**
```
[2026-02-27 12:45:01] 📥 New file detected: memory\Inbox\test_urgent_task.md
[2026-02-27 12:45:03] 🧠 Triggering brain.py for: memory\Inbox\test_urgent_task
============================================================
🧠 Digital FTE Brain – Processing Task
🔄 Ralph Wiggum Stop Hook Enabled
🛡️ API Fallback: Moves to Needs_Action on error
============================================================
✅ Connected to Ollama (model: llama3.2)
[2026-02-27 12:45:04] 🧠 STARTING PROCESSING: memory\Inbox\test_urgent_task.md
[2026-02-27 12:45:04] 📊 Type: Task | Urgency: HIGH
[2026-02-27 12:45:04] 🔄 Iteration 1/10
[2026-02-27 12:45:05] 🤖 LLM Response:
After analyzing this urgent task...
MOVE_TO: Needs_Action
SUMMARY: Urgent project deadline requiring CEO attention
INSIGHT: High priority - needs immediate review for client meeting
...
[2026-02-27 12:45:05] ✅ TASK COMPLETE
------------------------------------------------------------
✅ Processing complete!
   Destination: memory\Needs_Action\20260227_124505_🔴_test_urgent_task.md
   Task: Urgent Task: Project Deadline Tomorrow
   Summary: Urgent project deadline requiring CEO attention
   Insight: High priority - needs immediate review
   Iterations: 1
[2026-02-27 12:45:06] ✅ Successfully processed: memory\Inbox\test_urgent_task.md
```

---

### Step 6: Verify Results

Open a new terminal or file explorer and check:

#### A. Files Were Moved
```bash
# Check Needs_Action folder (urgent tasks should be here)
ls memory/Needs_Action/

# Check Done folder (informational tasks should be here)
ls memory/Done/

# Check Inbox folder (should be empty now)
ls memory/Inbox/
```

**Expected Result:**
- `test_urgent_task.md` → `memory/Needs_Action/`
- `test_normal_task.md` → `memory/Needs_Action/`
- `test_informational.md` → `memory/Done/`

#### B. Check the Logs
```bash
# View brain log
cat memory/Logs/brain-log.md

# View watcher log
cat memory/Logs/watcher_2026-02-27.log
```

**Expected Output (brain-log.md):**
```markdown
## [2026-02-27 12:45:04] 🧠 STARTING PROCESSING: memory\Inbox\test_urgent_task.md
...
## [2026-02-27 12:45:05] ✅ CEO Briefing updated: Urgent Task: Project Deadline Tomorrow
## [2026-02-27 12:45:05] ✅ TASK COMPLETE (Ralph Wiggum Stop Hook triggered)
```

#### C. Check the Dashboard
```bash
cat memory/Dashboard.md
```

**Expected Updates:**
1. **Tasks Overview** – Counters updated
2. **Recent Tasks table** – New entries added
3. **Latest CEO Briefing** – New entries with Summary + Insight

---

## Detailed Verification Checklist

### ✅ File System Watcher

| Check | Command | Expected Result |
|-------|---------|-----------------|
| Inbox empty after processing | `ls memory/Inbox/` | No .md files |
| Files moved to correct folders | `ls memory/Needs_Action/` | 2-3 files with 🔴 or 🟡 prefix |
| Done folder has informational | `ls memory/Done/` | Files with 🟢 prefix |

### ✅ Brain Processing

| Check | Command | Expected Result |
|-------|---------|-----------------|
| Brain log exists | `cat memory/Logs/brain-log.md` | Has processing entries |
| Iterations logged | `grep "Iteration" memory/Logs/brain-log.md` | Shows 1-10 iterations |
| Tasks completed | `grep "TASK COMPLETE" memory/Logs/brain-log.md` | Shows completion |

### ✅ Dashboard Updates

| Check | What to Look For |
|-------|------------------|
| **Tasks Overview** | Inbox=0, Needs_Action=2, Done=1 |
| **Recent Tasks table** | 3 new rows with Time, Task, Summary, Status |
| **CEO Briefing** | 3 new entries with Summary + Insight |

### ✅ File Metadata

Open a processed file:
```bash
cat memory/Needs_Action/20260227_*_test_urgent_task.md
```

**Should have at the end:**
```markdown
---
**Processed by Digital FTE:** 2026-02-27 12:45:05
- **Urgency:** HIGH
- **Type:** task
- **Routing:** Needs_Action
- **Reasoning:** Contains 'deadline' and 'urgent' keywords
- **Suggested Action:** Review for client meeting preparation
```

---

## Test Email Integration (Optional)

### Prerequisites

1. **Enable 2-Factor Authentication** on your Google Account

2. **Create App Password:**
   - Go to: https://myaccount.google.com/apppasswords
   - Select "Mail" → "Other (Custom name)"
   - Name it "Digital FTE"
   - Copy the 16-character password

3. **Configure .env:**
   ```bash
   # Create .env file
   echo "IMAP_HOST=imap.gmail.com" > .env
   echo "IMAP_PORT=993" >> .env
   echo "IMAP_USER=your-email@gmail.com" >> .env
   echo "IMAP_PASS=your-16-char-app-password" >> .env
   ```

4. **Restart watcher:**
   - Press Ctrl+C to stop
   - Run `python watcher.py` again

### Test Email Processing

1. **Send yourself a test email:**
   - From: Any email address
   - To: Your Gmail address
   - Subject: `Test Digital FTE: Urgent Task`
   - Body: `Please review this urgent task by end of day.`

2. **Wait up to 60 seconds** – the poller runs every 60s

3. **Watch for output:**
   ```
   [2026-02-27 12:50:15] 📧 Fetched 1 new email(s)
   [2026-02-27 12:50:15] 📧 New email saved: email_20260227_125015_Test_Digital_FTE_Urgent_Task.md
   [2026-02-27 12:50:16] 📥 New file detected: ...
   ```

4. **Verify:** Email should be processed like a regular task

---

## Troubleshooting

### "Ollama not running"
```bash
# Start Ollama server
"C:\Users\a\AppData\Local\Programs\Ollama\ollama.exe" serve
```

### "Files not being processed"
- Check file has `.md` extension
- Wait 2 seconds for cool-down period
- Check `memory/Logs/watcher_*.log` for errors

### "LLM timeout/error"
- Check Ollama is running: `curl http://localhost:11434/api/tags`
- Check model is pulled: `ollama list` (or check via API)
- Try pulling model again if needed

### "Email not fetching"
- Verify .env file exists and has correct values
- Use App Password, not regular password
- Check `memory/Logs/email_poller_*.log` for errors
- Make sure you have unread emails in your inbox

---

## Success Indicators

Your Bronze tier is working if you see:

✅ **Terminal Output:**
- "✅ Ollama is running and accessible"
- "👀 Monitoring: memory\Inbox"
- Files being processed with "✅ Processing complete!"

✅ **File System:**
- Files disappear from `memory/Inbox/`
- Files appear in `memory/Needs_Action/` or `memory/Done/`
- Files have timestamp + emoji prefix

✅ **Dashboard:**
- Recent Tasks table has new entries
- CEO Briefing has new entries with Summary + Insight

✅ **Logs:**
- `memory/Logs/brain-log.md` has processing entries
- `memory/Logs/watcher_*.log` has file detection entries

---

## What to Do Next

Once Bronze tier is verified working:

1. **Keep the watcher running** – It works 24/7
2. **Drop real tasks** in `memory/Inbox/` as .md files
3. **Check Dashboard** daily for CEO Briefing updates
4. **Review Needs_Action** folder for tasks requiring attention
5. **Archive done tasks** from Done folder when needed

---

**🏆 Congratulations! Your Digital FTE Bronze tier is operational!**
