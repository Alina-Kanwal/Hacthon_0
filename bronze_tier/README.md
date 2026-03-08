# Digital FTE – Personal AI Employee (Hackathon 0)

> **Bronze Tier – Foundation** | 100% Free | Local-First | Ollama-Powered

Your autonomous Digital Full-Time Equivalent (FTE) – an AI employee that manages tasks 24/7 on autopilot.

---

## What is This?

A "Digital FTE" is an autonomous AI agent that acts like a real employee:
- 🔄 **Proactive**, not reactive (no chatbot waiting for commands)
- 🔒 **Local-first**, privacy-focused (all data on your machine)
- 🧠 **Human-in-the-loop** (asks for help when uncertain)
- 🤖 **Uses local Ollama LLM** (100% free, no API keys)

---

## Quick Start

### 1. Install Ollama

Download and install Ollama from https://ollama.com

### 2. Pull a Model

```bash
ollama run llama3.2
```

Or for coding tasks:
```bash
ollama run qwen2.5-coder:32b
```

### 3. Install Python Dependencies

```bash
# Create virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
uv pip install watchdog openai python-dotenv requests
```

Or with pip:
```bash
pip install watchdog openai python-dotenv requests
```

### 4. Start Ollama Server

```bash
ollama serve
```

Keep this running in a terminal.

### 5. Start the Watcher

In a new terminal:

```bash
python watcher.py
```

You should see:
```
🤖 Digital FTE Watcher – Starting Up
📁 Directory structure verified/created
✅ Ollama is running and accessible
👀 Monitoring: memory/Inbox
📝 Logging to: memory/Logs
🧠 Brain: brain.py
⌨️ Press Ctrl+C to stop
```

### 6. Test It

**Option A: Use Pre-Created Test Files**

Three test files have already been created in `memory/Inbox/`:

1. **test_urgent_task.md** – Urgent task (should route to Needs_Action 🔴)
2. **test_informational.md** – Informational (should route to Done 🟢)
3. **test_normal_task.md** – Normal task (should route to Needs_Action 🟡)

Once watcher.py is running, these files will be automatically processed!

**Option B: Create Your Own Test Task**

```bash
echo "# My Test Task

This is an urgent task that needs attention today.
Please review and prioritize accordingly.
" > memory/Inbox/my_test.md
```

### 7. Verify Processing

After a few seconds, check the following:

1. **File moved correctly:**
   ```bash
   ls memory/Needs_Action/
   ls memory/Done/
   ```

2. **Brain log updated:**
   ```bash
   cat memory/Logs/brain-log.md
   ```

3. **Dashboard updated:**
   ```bash
   cat memory/Dashboard.md
   # Look under ## Latest CEO Briefing
   ```

4. **File has processing metadata:**
   ```bash
   cat memory/Needs_Action/<moved_file>.md
   # Should show classification metadata at the end
   ```

---

## Project Structure

```
hackthon_zero_final/
├── brain.py              # LLM-powered reasoning engine
├── watcher.py            # File system monitor
├── .env.example          # Configuration template
├── README.md             # This file
└── memory/
    ├── Inbox/            # 📥 Drop tasks here
    ├── Needs_Action/     # ⏳ Tasks requiring your attention
    ├── Done/             # ✅ Completed tasks
    ├── Logs/             # 📝 Activity logs
    ├── Dashboard.md      # 📊 Status overview
    ├── Company_Handbook.md  # 📖 Rules & protocols
    └── SKILL.md          # 🛠️ Available capabilities
```

---

## How It Works

### The Workflow

**For File Drops:**
```
1. You drop a .md file in memory/Inbox/
            ↓
2. watcher.py detects the new file
            ↓
3. brain.py reads and processes using Ollama (Ralph Wiggum Stop Hook)
            ↓
4. LLM iterates until MOVE_TO: appears
            ↓
5. Commands parsed: MOVE_TO, SUMMARY, INSIGHT
            ↓
6. File is routed to Needs_Action or Done
            ↓
7. CEO Briefing updated with SUMMARY + INSIGHT
            ↓
8. All actions logged to memory/Logs/
```

**For Emails:**
```
1. Gmail poller checks for unread emails (every 60s)
            ↓
2. New emails saved as .md in memory/Inbox/
            ↓
3. watcher.py detects new email files
            ↓
4. brain.py processes with proactive AI reasoning
            ↓
5. Email analyzed, routed, logged, briefed
            ↓
6. CEO sees summary + insight in Dashboard
```

### Ralph Wiggum Stop Hook

The brain uses an iterative approach:
- Calls LLM multiple times (max 10 iterations)
- Stops when `MOVE_TO:` appears (primary completion signal)
- Also stops on: "I'm done", "Task complete", or "Processing complete"
- Each iteration builds on previous context
- Enables multi-step reasoning and decision-making

### LLM Commands

The LLM outputs structured commands:
- **MOVE_TO:** Needs_Action | Done | Inbox (required for completion)
- **SUMMARY:** One-line summary of the task/email
- **INSIGHT:** Key point for CEO
- **TASK_NAME:** Brief task identifier
- **LOG:** Action summary

**Example Output:**
```
After analyzing this email, I can see it requires a response.

MOVE_TO: Needs_Action
SUMMARY: Client requesting project timeline update
INSIGHT: Client seems concerned about delivery dates - consider scheduling a call to reassure them.

I'm done processing this email.
```

### Task Classification

The Digital FTE classifies tasks by:
- **Urgency:** HIGH (🔴), MEDIUM (🟡), LOW (🟢)
- **Type:** task, email, information, request
- **Routing:** Needs_Action (your attention needed) or Done (archived)

**Keywords for HIGH urgency:**
- urgent, asap, today, emergency, deadline, important

---

## Configuration

### Change the Ollama Model

Edit `brain.py`:
```python
MODEL = "qwen2.5-coder:32b"  # Or any model you've pulled
```

### Environment Variables (Optional)

Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

Edit for your preferences.

---

## Email Integration (Gmail Polling)

Your Digital FTE can automatically fetch and process emails!

### Setup Gmail Polling

1. **Enable 2-Factor Authentication** on your Google Account (if not already enabled)

2. **Create an App Password:**
   - Go to: https://myaccount.google.com/apppasswords
   - Select "Mail" and "Other (Custom name)" → name it "Digital FTE"
   - Copy the 16-character password

3. **Configure .env file:**
   ```bash
   cp .env.example .env
   ```

   Edit `.env` with your credentials:
   ```env
   IMAP_HOST=imap.gmail.com
   IMAP_PORT=993
   IMAP_USER=your-email@gmail.com
   IMAP_PASS=your-16-char-app-password
   ```

4. **Restart the watcher** – it will now poll Gmail every 60 seconds!

### Test Email Processing

1. **Start the watcher:**
   ```bash
   python watcher.py
   ```

2. **Send yourself a test email:**
   - Subject: `Test Task: Review Project Proposal`
   - Body: `Please review the attached proposal and provide feedback by Friday.`

3. **Watch the magic:**
   - Within 60 seconds, the email will be fetched
   - Saved as `email_YYYYMMDD_HHMMSS_Test_Task_Review_Project_Proposal.md`
   - Processed by brain.py
   - Moved to Needs_Action or Done
   - CEO Briefing updated!

### Email Processing

Emails are processed with the same intelligence as tasks:
- Analyzed for urgency and action required
- Routed to Needs_Action (needs response) or Done (informational)
- Summary and insight added to CEO Briefing
- Full email content preserved for reference

---

## Bronze Tier Capabilities

✅ **Foundation:**
- Memory folder structure (Markdown-based)
- File watcher (detects Inbox changes)
- Brain with Ollama integration (no API keys needed!)
- Ralph Wiggum Stop Hook (iterative processing)
- LLM command parsing (MOVE_TO, LOG, etc.)
- File routing between folders
- Activity logging (brain-log.md, daily logs)
- Dashboard updates with CEO Briefing entries
- Processing metadata appended to files

✅ **Email Integration:**
- Gmail polling every 60 seconds (IMAP)
- Auto-save emails as .md in Inbox
- Proactive email processing with reasoning
- Summary + Insight extraction for CEO Briefing

✅ **Skills:**
- Task Classifier (urgency detection, routing)
- Email Processor (Gmail → Inbox → Routing)
- Multi-step reasoning (via Ralph Wiggum Stop Hook)
- Dashboard reporter (CEO Briefing updates)
- File metadata tagging

---

## Next Steps (Silver Tier)

🔜 **Coming Soon:**
- ✅ Gmail watcher (IMAP integration) – **DONE!**
- WhatsApp monitor
- Advanced skills (file organizer, scheduler)
- Calendar integration
- Better autonomy and decision-making

---

## Troubleshooting

### "Cannot connect to Ollama"
- Make sure Ollama is running: `ollama serve`
- Check Ollama is installed: `ollama --version`
- Verify model is pulled: `ollama list`

### "File not being processed"
- Check file has `.md` extension
- Wait 2 seconds for cool-down period
- Check `memory/Logs/` for errors

### "ImportError: No module named 'watchdog'"
- Install dependencies: `pip install watchdog openai python-dotenv requests`

### "Email configuration not found"
- Make sure `.env` file exists in the project directory
- Verify IMAP_USER and IMAP_PASS are set
- Use Gmail App Password, not your regular password
- Get App Password: https://myaccount.google.com/apppasswords

### "IMAP error: Authentication failed"
- Double-check your email and app password
- Make sure 2-factor authentication is enabled
- Generate a new App Password if needed
- For Gmail, enable "Less secure app access" is NOT needed with App Passwords

### "Emails not being fetched"
- Check that `.env` is loaded (watcher logs "✅ Environment loaded")
- Verify IMAP_HOST and IMAP_PORT are correct
- Check `memory/Logs/email_poller_*.log` for errors
- Make sure you have unread emails in your inbox

---

## License

MIT License – Built for Hackathon 0: Personal AI Employee

---

**Your Digital FTE is ready to work. Drop a task in the Inbox!** 🚀
