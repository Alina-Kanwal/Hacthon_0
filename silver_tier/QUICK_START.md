# Quick Start – Analytics & Debouncing

> **Silver Tier++ – Ready for Testing**
> **Date:** 2026-02-28

---

## What's Complete ✅

### 1. Analytics System (brain.py)
- **AnalyticsManager class** – Tracks all task processing metrics
- **Daily statistics** – Tasks processed, urgent tasks, avg priority, avg time
- **Bottleneck detection** – High urgency, complex tasks alerts
- **JSON storage** – `memory/analytics.json` for persistent metrics
- **Dashboard updates** – Auto-updates Analytics section

### 2. Debouncing (watcher.py)
- **7-second debounce** – Prevents duplicate processing
- **Smart detection** – Skips if file modified during debounce period
- **Multi-channel** – Works for Inbox and WhatsApp_Inbox

### 3. Updated Watcher
- Now uses **brain.py** (full analytics) instead of simple_brain.py
- All processing tracked automatically

---

## Quick Test (2 minutes)

### Option 1: Test with Watcher (Recommended)

```bash
# Terminal 1: Start Ollama
"C:\Users\a\AppData\Local\Programs\Ollama\ollama.exe" serve

# Terminal 2: Start Watcher
cd C:\Users\a\Desktop\quarter_4\hackthon_zero_final\bronze_tier
python watcher.py

# Terminal 3: Create test task (will auto-process after 7 seconds)
echo "# Test: Customer asking about pricing" > memory/Inbox/test_analytics.md
```

**Expected Output:**
```
📥 [Inbox] New file detected: test_analytics.md
[7 second wait...]
🧠 [Inbox] Triggering brain.py for: test_analytics.md
✅ Connected to Ollama
🧠 STARTING MULTI-STEP PROCESSING
✅ Processing complete!
📊 Analytics Updated: Check Dashboard.md for today's stats
```

---

### Option 2: Test Directly

```bash
# Process existing test file
cd C:\Users\a\Desktop\quarter_4\hackthon_zero_final\bronze_tier
python brain.py memory/Inbox/simple_question.md Inbox
```

**Check Results:**
```bash
# View analytics
cat memory/analytics.json | python -m json.tool

# View dashboard
cat memory/Dashboard.md | grep -A 20 "## Analytics"
```

---

## Verify Debouncing

```bash
# Create file
echo "# Test" > memory/Inbox/debounce_test.md

# Immediately modify (within 5 seconds)
echo "# Test - Modified" >> memory/Inbox/debounce_test.md
```

**Expected:**
- File processed only ONCE
- Watcher shows: "⏸️ Debouncing: File was recently modified, skipping duplicate processing"

---

## What You'll See

### Dashboard Analytics Section
```markdown
## Analytics

### Today's Performance (2026-02-28)

| Metric | Value |
|--------|-------|
| **Tasks Processed** | 1 |
| **Urgent Tasks** | 0 |
| **Multi-Step Tasks** | 0 |
| **Replies Generated** | 1 |
| **Avg Priority Score** | 7.0/10 |
| **Avg Processing Time** | 12.5s |
| **Total Iterations** | 1 |
| **Self-Corrections** | 0 |
```

### Analytics JSON
```json
{
  "tasks_processed": [
    {
      "timestamp": "2026-02-28 14:30:15",
      "task_name": "Customer Pricing Inquiry",
      "priority_score": 7,
      "processing_time": 12.5
    }
  ],
  "daily_stats": {
    "2026-02-28": {
      "total_tasks": 1,
      "urgent_tasks": 0,
      "avg_priority": 7.0
    }
  }
}
```

---

## Files Modified

| File | Change |
|------|--------|
| `watcher.py` | Now uses `brain.py` instead of `simple_brain.py` |
| `brain.py` | Full analytics integration (AnalyticsManager class) |
| `memory/Dashboard.md` | Analytics section added |
| `memory/analytics.json` | Auto-created on first task |

---

## Testing Checklist

- [ ] Start Ollama: `ollama serve`
- [ ] Start watcher: `python watcher.py`
- [ ] Create test file in Inbox
- [ ] Wait 7 seconds for processing
- [ ] Check `memory/analytics.json` created
- [ ] Check Dashboard Analytics section updated
- [ ] Test debouncing (modify file quickly)
- [ ] Verify only ONE processing event

---

## Troubleshooting

### "Ollama not connected"
```bash
# Start Ollama first
"C:\Users\a\AppData\Local\Programs\Ollama\ollama.exe" serve
```

### "Analytics not updating"
```bash
# Check watcher is using brain.py (not simple_brain.py)
grep BRAIN_SCRIPT watcher.py
# Should show: BRAIN_SCRIPT = Path("brain.py")
```

### "Debouncing not working"
```bash
# Verify DEBOUNCE_SECONDS = 5
grep DEBOUNCE_SECONDS watcher.py
```

---

## Success Indicators

✅ **Analytics Working:**
- `memory/analytics.json` created after first task
- Dashboard Analytics section shows numbers > 0
- All metrics increment correctly

✅ **Debouncing Working:**
- No duplicate processing
- "Debouncing" message appears in watcher log
- 7-second wait prevents false triggers

---

**🎉 Silver Tier++ with Analytics – Ready to Test!**

All features implemented and integrated:
- ✅ Multi-step autonomy (Chain-of-Thought)
- ✅ Self-correction
- ✅ Analytics & real-time updates
- ✅ Debouncing (no duplicates)
- ✅ Multi-channel support
- ✅ Agent skills system

---

*Quick Start Guide – February 28, 2026*
*Digital FTE – Silver Tier++ Final*
