# Modular Watchers System – Silver Tier

## Overview

The Silver Tier introduces a **modular, extensible watcher system** that allows multiple independent watchers to run in parallel, all writing to a unified `memory/Inbox/` directory.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    MODULAR WATCHERS                         │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   │
│  │   Gmail      │   │  Filesystem  │   │  WhatsApp    │   │
│  │   Watcher    │   │   Watcher    │   │  (Future)    │   │
│  └──────┬───────┘   └──────┬───────┘   └──────┬───────┘   │
│         │                   │                   │           │
│         └───────────────────┼───────────────────┘           │
│                             ▼                               │
│                    ┌──────────────┐                         │
│                    │ Unified      │                         │
│                    │ Inbox        │                         │
│                    │ memory/      │                         │
│                    │   Inbox/     │                         │
│                    └──────┬───────┘                         │
│                           │                                 │
│                           ▼                                 │
│                    ┌──────────────┐                         │
│                    │ watcher.py   │                         │
│                    │ (Bronze)     │                         │
│                    └──────┬───────┘                         │
│                           │                                 │
│                           ▼                                 │
│                    ┌──────────────┐                         │
│                    │ simple_brain │                         │
│                    │ brain.py     │                         │
│                    └──────────────┘                         │
└─────────────────────────────────────────────────────────────┘
```

## Available Watchers

### 1. Gmail Watcher (`watcher-01-gmail`)

Monitors Gmail inbox via IMAP and writes new emails to Inbox.

**Features:**
- IMAP email polling
- Unread email detection
- Configurable poll interval (default: 60 seconds)
- Duplicate prevention

**Configuration:**
```bash
# In .env file
GMAIL_ENABLED=true
IMAP_HOST=imap.gmail.com
IMAP_PORT=993
IMAP_USER=your-email@gmail.com
IMAP_PASS=your-16-char-app-password
GMAIL_POLL_INTERVAL=60
```

**Usage:**
```bash
python watchers/run_watchers.py --gmail
```

---

### 2. Filesystem Watcher (`watcher-02-filesystem`)

Monitors a folder for new files and writes them to Inbox.

**Features:**
- Real-time file system monitoring (uses watchdog)
- Configurable file patterns (*.md, *.txt, etc.)
- Recursive or non-recursive watching
- Duplicate prevention via file hashing
- Optional move to Done after processing

**Configuration:**
```bash
# In .env file
FILESYSTEM_ENABLED=true
FILESYSTEM_WATCH_PATH=memory/Watched_Folder
FILESYSTEM_PATTERNS=*.md,*.txt
FILESYSTEM_RECURSIVE=false
```

**Usage:**
```bash
python watchers/run_watchers.py --fs
```

**Testing:**
```bash
# Start the filesystem watcher
run-watchers.bat --fs

# In another terminal, drop a test file
echo "# Test Task

This is a test task from the filesystem watcher." > memory/Watched_Folder/test.md

# Check memory/Inbox/ for the new task
ls memory/Inbox/
```

---

## Unified Inbox Format

All watchers write to `memory/Inbox/` using a **unified format** with YAML metadata headers:

```markdown
---
source: gmail
type: email
from: sender@example.com
subject: Email Subject
timestamp: 2026-03-03T12:34:56
raw_data: Email ID: 12345
---

# Email Subject

**From:** sender@example.com
**Date:** Mon, 03 Mar 2026 12:34:56 +0000
**Subject:** Email Subject

---

Email body content here...
```

This format ensures that:
1. **Bronze tier processing remains unchanged** - simple_brain.py and brain.py don't need modifications
2. **Source is always traceable** - metadata preserves origin
3. **Easy filtering** - can filter by source, type, etc.
4. **Future-proof** - new watchers can add more metadata fields

---

## Launcher Script

### `run-watchers.bat` (Windows)

```bash
# List available watchers
run-watchers.bat --list

# Start all enabled watchers
run-watchers.bat

# Start specific watcher
run-watchers.bat --gmail
run-watchers.bat --fs
```

### `python watchers/run_watchers.py` (Cross-platform)

```bash
# List available watchers
python watchers/run_watchers.py --list

# Start all enabled watchers
python watchers/run_watchers.py

# Start specific watcher
python watchers/run_watchers.py --gmail
python watchers/run_watchers.py --fs
```

---

## Directory Structure

```
silver_tier/
├── watchers/                    ← NEW: Modular watchers
│   ├── __init__.py
│   ├── base_watcher.py          ← Base class for all watchers
│   ├── run_watchers.py          ← Launcher script
│   ├── watcher-01-gmail/        ← Gmail watcher
│   │   ├── gmail_watcher.py
│   │   └── config.example.yaml
│   ├── watcher-02-filesystem/   ← Filesystem watcher
│   │   ├── filesystem_watcher.py
│   │   └── config.example.yaml
│   └── README.md                ← This file
│
├── watcher.py                   ← UNCHANGED: Bronze tier
├── simple_brain.py              ← UNCHANGED: Bronze tier
├── brain.py                     ← UNCHANGED: Bronze tier
├── run-silver.bat               ← UNCHANGED: Original launcher
├── run-watchers.bat             ← NEW: Modular watchers launcher
│
└── memory/
    ├── Inbox/                   ← All watchers write here
    ├── Watched_Folder/          ← Folder for filesystem watcher
    └── [... unchanged ...]
```

---

## Adding New Watchers

### Step 1: Create Watcher Directory

```bash
mkdir watchers/watcher-03-myservice
```

### Step 2: Create `__init__.py`

```python
from .myservice_watcher import MyServiceWatcher

__all__ = ['MyServiceWatcher']
```

### Step 3: Create Watcher Class

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from base_watcher import BaseWatcher

class MyServiceWatcher(BaseWatcher):
    def __init__(self, config):
        super().__init__("myservice", config)
        # Your initialization here

    def watch(self):
        while self.is_running:
            # Your monitoring logic here
            items = self.fetch_items()

            for item in items:
                self.write_to_inbox(
                    content=item.content,
                    metadata={
                        'source': 'myservice',
                        'type': 'message',
                        'from': item.sender,
                        'subject': item.subject,
                    }
                )

            time.sleep(self.poll_interval)

    def cleanup(self):
        # Your cleanup logic here
        pass
```

### Step 4: Register in Launcher

Add to `watchers/run_watchers.py`:

```python
from watcher_03_myservice.myservice_watcher import MyServiceWatcher

watcher_classes = {
    'gmail': GmailWatcher,
    'filesystem': FilesystemWatcher,
    'myservice': MyServiceWatcher  # NEW
}
```

---

## Testing

### Test Filesystem Watcher

```bash
# Terminal 1: Start filesystem watcher
python watchers/run_watchers.py --fs

# Terminal 2: Create test file
cat > memory/Watched_Folder/test.md << 'EOF'
# Test Task from Filesystem Watcher

This is a test task to verify the filesystem watcher is working.
EOF

# Check Inbox
ls memory/Inbox/
cat memory/Inbox/filesystem_*.md
```

### Test Gmail Watcher

```bash
# Configure .env with Gmail credentials
cp .env.example .env
# Edit .env: Set GMAIL_ENABLED=true and add credentials

# Start Gmail watcher
python watchers/run_watchers.py --gmail

# Send yourself a test email
# Check memory/Inbox/ for new email
```

---

## Troubleshooting

### Watcher not starting

1. Check enabled in `.env`:
   ```bash
   GMAIL_ENABLED=true
   FILESYSTEM_ENABLED=true
   ```

2. Check logs for errors

3. Run with `--list` to verify watcher exists

### Files not appearing in Inbox

1. Check file patterns match (for filesystem watcher)

2. Check permissions on watched folder

3. Check `memory/Inbox/` directory exists

### Gmail authentication failed

1. Use App Password, NOT regular password

2. Enable 2-Factor Authentication on Google Account

3. Generate App Password: https://myaccount.google.com/apppasswords

---

## Future Watchers

Planned for Silver Tier:

- [ ] **watcher-03-whatsapp**: WhatsApp message polling
- [ ] **watcher-04-linkedin**: LinkedIn message monitoring
- [ ] **watcher-05-calendar**: Calendar event monitoring
- [ ] **watcher-06-slack**: Slack message polling
- [ ] **watcher-07-jira**: JIRA ticket monitoring

---

## Bronze Tier Compatibility

✅ **100% Bronze Compatible**

- Original `watcher.py` unchanged
- Original `simple_brain.py` unchanged
- Original `brain.py` unchanged
- Original `run-silver.bat` unchanged
- All Bronze features work exactly as before

**The modular watchers system is an ADDITION, not a replacement.**

---

*Modular Watchers System – Silver Tier*
*Version 1.0.0*
*Date: 2026-03-03*
