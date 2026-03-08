# Digital FTE – Bronze Tier Project Overview

> **Project:** Personal AI Employee (Hackathon 0)
> **Tier:** Bronze (Foundation)
> **Status:** ✅ Complete & Working
> **Date:** February 27, 2026

---

## 🎯 What is This?

A **Digital Full-Time Equivalent (FTE)** – an autonomous AI agent that acts like a real employee managing tasks 24/7 on autopilot. It's **local-first**, **privacy-focused**, and uses **free local AI** (Ollama) instead of paid APIs.

---

## 📊 Project Statistics

| Metric | Count |
|--------|-------|
| **Total Python Code** | 1,287 lines |
| **brain.py** | 709 lines (LLM processing engine) |
| **watcher.py** | 443 lines (file monitor + Gmail poller) |
| **simple_brain.py** | 135 lines (fast action processor) |
| **Memory Folders** | 4 (Inbox, Needs_Action, Done, Logs) |
| **Dependencies** | 4 (watchdog, openai, python-dotenv, requests) |
| **Documentation Files** | 7 (README, TESTING, bronze-complete, etc.) |

---

## 🏗️ Project Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    DIGITAL FTE SYSTEM                       │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐         ┌──────────────┐                 │
│  │   INBOX      │────────▶│   WATCHER    │                 │
│  │  Drop files  │         │  (File+Email)│                 │
│  └──────────────┘         └──────┬───────┘                 │
│                                    │                         │
│                                    ▼                         │
│                            ┌──────────────┐                 │
│                            │   BRAIN      │                 │
│                            │  (simple/    │                 │
│                            │   full LLM)  │                 │
│                            └──────┬───────┘                 │
│                                   │                         │
│                ┌──────────────────┼──────────────────┐      │
│                ▼                  ▼                  ▼      │
│        ┌──────────────┐  ┌──────────────┐  ┌────────────┐│
│        │NEEDS_ACTION  │  │    DONE      │  │  DASHBOARD ││
│        │Action files  │  │Original files│  │CEO Briefing││
│        └──────────────┘  └──────────────┘  └────────────┘│
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 🚀 Core Functionality

### 1. File Watcher (watcher.py)
**What it does:** Monitors the `memory/Inbox/` folder for new `.md` files

**Features:**
- **Real-time file detection** using `watchdog` library
- **Gmail polling** every 60 seconds (optional, requires .env config)
- **Automatic triggering** of brain processing
- **Prevents duplicate processing** (tracks processed files)
- **Runs continuously** (while True loop)

**How it works:**
```
User drops file → Watcher detects → Calls brain.py → File processed
```

---

### 2. Action Processor (simple_brain.py)
**What it does:** Creates detailed action notification files when tasks are created

**Features:**
- **Extracts file metadata** (name, size, content)
- **Detects title** from first heading in file
- **Moves original file** to Done folder
- **Creates action notification** in Needs_Action
- **Prevents reprocessing** by moving files immediately

**Input:** File in Inbox
```markdown
# My Task

Complete the project report by Friday.
```

**Output:** Action file in Needs_Action
```markdown
# Action Notification: File Created in Inbox

## File Information
**File Name:** my_task.md
**Title:** My Task
**Created in Inbox:** 2026-02-27 13:29:54
**File Size:** 68 bytes
**Status:** Pending Review
**Priority:** Medium

## Event Description
A new file has been **created in the Inbox** folder.

## Processing Details
- **Original File:** my_task.md
- **Moved To Done:** 20260227_132954_my_task.md
...
```

---

### 3. LLM Brain (brain.py)
**What it does:** Advanced processing using local Ollama AI

**Features:**
- **Ralph Wiggum Stop Hook** – Iterates LLM calls until decision made
- **Command parsing** – Extracts MOVE_TO, SUMMARY, INSIGHT from LLM
- **Urgency detection** – HIGH/MEDIUM/LOW based on keywords
- **API fallback** – Moves to Needs_Action on error
- **CEO Briefing updates** – Adds insights to Dashboard
- **Windows encoding fix** – Handles UTF-8 properly

**What it analyzes:**
```python
- Task type (email vs task)
- Urgency level (keywords: urgent, asap, today, deadline)
- Action required (respond, review, ignore)
- Key insights for CEO
```

---

## 📁 Memory Folder Structure

```
memory/
├── Inbox/           ← Drop tasks here (.md files)
│   └── task.md      ← User creates files here
│
├── Needs_Action/    ← Action notifications go here
│   └── action_20260227_132954_task.md  ← One per input file
│
├── Done/            ← Original files moved here
│   └── 20260227_132954_task.md         ← With timestamp prefix
│
├── Logs/            ← System activity logs
│   ├── brain-log.md                    ← Processing log
│   └── watcher_2026-02-27.log          ← Daily watcher log
│
├── Dashboard.md     ← Status overview + CEO Briefing
├── Company_Handbook.md  ← Rules & protocols
└── SKILL.md         ← Available capabilities
```

---

## 💡 How to Use It

### Step 1: Start Ollama (Terminal 1)
```bash
"C:\Users\a\AppData\Local\Programs\Ollama\ollama.exe" serve
```

### Step 2: Start the Watcher (Terminal 2)
```bash
cd C:\Users\a\Desktop\quarter_4\hackthon_zero_final\bronze_tier
python watcher.py
```

### Step 3: Drop Tasks in Inbox
Create any `.md` file in `memory/Inbox/`:

```markdown
# Important Task

Complete the sales report by Friday.

This is urgent for the client meeting.
```

### Step 4: Watch the Magic
Within seconds:
1. ✅ **Action file created** in `Needs_Action/`
2. ✅ **Original file moved** to `Done/`
3. ✅ **Log entries written** to `Logs/`

---

## 🎨 What Gets Created

### Example: You create `urgent_task.md` in Inbox

**In Needs_Action:**
```markdown
# Action Notification: File Created in Inbox

## File Information
**File Name:** urgent_task.md
**Title:** Urgent Task
**Created in Inbox:** 2026-02-27 13:29:54
**File Size:** 123 bytes
**Status:** Pending Review
**Priority:** Medium
**Location:** memory/Inbox/urgent_task.md

## Event Description
A new file has been **created in the Inbox** folder.

## Processing Details
- **Original File:** urgent_task.md
- **Moved To Done:** 20260227_132954_urgent_task.md
- **Detected Urgency:** MEDIUM
- **Classification:** Task/Email awaiting review

## Original File Content (Reference)
```
# Urgent Task

Complete the sales report by Friday.

This is urgent for the client meeting.
```
```

**In Done:**
```
20260227_132954_urgent_task.md  ← Original file moved here
```

---

## 🔧 Key Features Implemented

### ✅ File System Monitoring
- Detects new `.md` files in Inbox
- Triggers processing within 2 seconds
- Prevents duplicate processing

### ✅ Action Notification Generation
- Creates detailed info file for each task
- Includes: filename, title, size, timestamp, status
- Shows original file content
- Tracks processing timeline

### ✅ File Routing
- Original files → Done (with timestamp)
- Action notifications → Needs_Action
- One action file per input file

### ✅ Logging
- All activity logged with timestamps
- Daily log files (watcher_YYYY-MM-DD.log)
- Central processing log (brain-log.md)

### ✅ Error Handling
- Windows UTF-8 encoding support
- File not found checks
- Duplicate processing prevention

---

## 📧 Optional Email Integration

To enable Gmail polling:

1. **Create `.env` file:**
```bash
IMAP_HOST=imap.gmail.com
IMAP_PORT=993
IMAP_USER=your-email@gmail.com
IMAP_PASS=your-16-char-app-password
```

2. **Restart watcher** – It will poll every 60 seconds

3. **Send yourself an email** – Auto-converted to task in Inbox

---

## 🎯 Use Cases

### 1. Task Management
```
Drop a task file → Get action notification → Track in Needs_Action
```

### 2. Document Organization
```
Drop document → Auto-categorized → Stored in Done with metadata
```

### 3. Email Processing
```
Send email to yourself → Auto-fetched → Converted to task → Processed
```

### 4. Quick Notes
```
Drop quick note → Action file created → Easy to review later
```

---

## 📈 Bronze Tier Capabilities

| Feature | Status | Description |
|---------|--------|-------------|
| File Watcher | ✅ Working | Detects new .md files in Inbox |
| Action Notifications | ✅ Working | Creates detailed action files |
| File Routing | ✅ Working | Inbox → Needs_Action + Done |
| Logging | ✅ Working | All activity logged with timestamps |
| Gmail Poller | ✅ Implemented | Optional (requires .env config) |
| LLM Processing | ✅ Implemented | brain.py with Ollama |
| Error Handling | ✅ Working | UTF-8 support, fallbacks |

---

## 🚀 How to Extend

### Silver Tier Ideas:
- WhatsApp integration
- File organizer (by type, date)
- Calendar integration
- Reminder scheduler

### Gold Tier Ideas:
- Full CRM integration
- Banking integration
- Odoo ERP integration
- Multi-agent coordination

---

## 📚 Files Reference

| File | Purpose | Lines |
|------|---------|-------|
| `watcher.py` | File system monitor + Gmail poller | 443 |
| `simple_brain.py` | Fast action processor | 135 |
| `brain.py` | Full LLM processing engine | 709 |
| `README.md` | User documentation | - |
| `TESTING.md` | Testing guide | - |
| `bronze-complete.md` | Completion checklist | - |

---

## 🏆 Bronze Tier Achievement Unlocked!

You have built:
- ✅ A working autonomous AI agent
- ✅ File-based task management system
- ✅ Action notification system
- ✅ Complete logging & tracking
- ✅ Extensible architecture for future tiers

**Your Digital FTE is ready to work 24/7!** 🚀
