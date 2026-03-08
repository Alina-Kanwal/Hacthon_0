# Silver Tier Testing Guide

> **Digital FTE – Silver Tier (Multi-Channel)**

---

## Quick Test (2 Minutes)

### Step 1: Start the Watcher

```bash
cd C:\Users\a\Desktop\quarter_4\hackthon_zero_final\bronze_tier
python watcher.py
```

**Expected Output:**
```
======================================================================
🤖 Digital FTE Watcher – Silver Tier (Multi-Channel)
======================================================================
📁 Directory structure verified/created
   - Monitoring: Inbox
   - Monitoring: WhatsApp_Inbox
👀 Watching: memory\Inbox
📱 Watching: memory\WhatsApp_Inbox
⌨️ Press Ctrl+C to stop
----------------------------------------------------------------------
```

---

### Step 2: Test WhatsApp Message

Create a test WhatsApp message:

```bash
echo "From: Alice Smith

Message: Can we reschedule our meeting to 4 PM today?

Something urgent came up." > memory\WhatsApp_Inbox\test_msg.md
```

**Watch for:**
```
📥 [WhatsApp] New file detected: test_msg.md
🧠 [WhatsApp] Triggering brain.py...
📱 [WhatsApp] Action notification created
```

---

### Step 3: Test Regular Task

Create a regular task:

```bash
echo "# Urgent Task

Please review the project proposal by end of day.
This is urgent!" > memory\Inbox\urgent.md
```

**Watch for:**
```
📥 [Inbox] New file detected: urgent.md
🧠 [Inbox] Triggering brain.py...
📧 [Inbox] Action notification created
```

---

## Verify Results

### Check WhatsApp Action File

```bash
cat memory\Needs_Action\whatsapp_*.md
```

**Should show:**
```markdown
# Action Notification: 📱 WhatsApp Message Received

## File Information
**File Name:** test_msg.md
**Title:** Message from Alice Smith
**Channel:** WhatsApp
**Sender:** Alice Smith
**Priority:** Medium
```

---

### Check Inbox Action File

```bash
cat memory\Needs_Action\action_*.md
```

**Should show:**
```markdown
# Action Notification: 📧 Inbox Message Received

## File Information
**File Name:** urgent.md
**Title:** Urgent Task
**Channel:** Inbox
**Priority:** High
```

---

## Compare Results

| Channel | Action File Prefix | Example Priority |
|---------|-------------------|------------------|
| **WhatsApp** | `whatsapp_*.md` | Medium (default) |
| **Inbox** | `action_*.md` | High (has "urgent") |

---

## Test Priority Detection

### High Priority (WhatsApp)
```bash
echo "From: Boss

Message: URGENT! Come to my office NOW.

Emergency meeting!" > memory\WhatsApp_Inbox\urgent.md
```

**Result:** Priority: High

---

### Low Priority (Inbox)
```bash
echo "# Weekly Newsletter

Here's your weekly update.
FYI only." > memory\Inbox\newsletter.md
```

**Result:** Priority: Low

---

## Channel Detection Test

### Test 1: Wrong Folder, Auto-Detection

```bash
# Put WhatsApp-style message in regular Inbox
echo "From: John

Message: Hey!" > memory\Inbox\wrong_folder.md
```

**Result:** Detected as "Inbox" (location-based)

---

### Test 2: WhatsApp Inbox

```bash
# Put in WhatsApp_Inbox
echo "From: John

Message: Hey!" > memory\WhatsApp_Inbox\correct_folder.md
```

**Result:** Detected as "WhatsApp" (location-based)

---

## Logging Test

Check the logs to see channel tags:

```bash
cat memory\Logs\watcher_*.log | tail -20
```

**Should show:**
```
[2026-02-28 14:30:22] 📥 [WhatsApp] New file detected: test_msg.md
[2026-02-28 14:30:24] 🧠 [WhatsApp] Triggering brain.py...
[2026-02-28 14:30:25] ✅ [WhatsApp] Successfully processed: test_msg.md
[2026-02-28 14:31:10] 📥 [Inbox] New file detected: urgent.md
[2026-02-28 14:31:12] 🧠 [Inbox] Triggering brain.py...
[2026-02-28 14:31:13] ✅ [Inbox] Successfully processed: urgent.md
```

---

## Success Indicators

Your Silver tier is working if:

✅ **Terminal shows:**
- "Watching: memory\Inbox"
- "Watching: memory\WhatsApp_Inbox"
- Channel tags: [WhatsApp], [Inbox]

✅ **Files created:**
- `whatsapp_*.md` in Needs_Action (for WhatsApp messages)
- `action_*.md` in Needs_Action (for Inbox tasks)

✅ **Action files show:**
- Correct channel detection
- Sender extracted (WhatsApp)
- Priority determined
- Content preview included

✅ **Logs show:**
- Channel-tagged entries
- Both channels being processed

---

## Troubleshooting

### "WhatsApp_Inbox not found"
```bash
mkdir memory\WhatsApp_Inbox
```

### "Channel not detected"
- Check file location (must be in correct folder)
- Restart watcher

### "Priority always Low"
- Check for keywords: urgent, asap, today, emergency
- WhatsApp defaults to Medium priority

---

## Next Steps

Once Silver tier is verified:

1. **Keep watcher running** – Monitors both channels 24/7
2. **Drop test files** in either Inbox or WhatsApp_Inbox
3. **Check action notifications** in Needs_Action
4. **Review channel tags** in logs
5. **Move to Gold tier** when ready!

---

**🏆 Silver Tier Testing Complete!**

Your Digital FTE now handles:
- ✅ Regular tasks (Inbox)
- ✅ WhatsApp messages (WhatsApp_Inbox)
- ✅ Priority detection
- ✅ Channel-specific notifications

---

*Silver Tier Testing Guide – Digital FTE*
*Date: February 28, 2026*
