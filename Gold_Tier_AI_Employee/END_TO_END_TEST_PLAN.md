# Gold Tier End-to-End Test Plan
## Complete 5-Step Verification

> **Prerequisites:** Ollama installed and running
> **Estimated Time:** 10 minutes
> **Expected Result:** Task completes successfully

---

## STEP 1: Preload Ollama Model (IMPORTANT!)

**Why:** Ollama needs to load llama3.2 into memory before tool calling works reliably.

**Windows:**
```batch
# Open Command Prompt or PowerShell
ollama serve

# In NEW terminal window:
ollama run llama3.2
# Keep this terminal OPEN - model stays loaded
```

**Linux/macOS:**
```bash
# Terminal 1: Start Ollama
ollama serve

# Terminal 2: Preload model
ollama run llama3.2
# Keep this terminal OPEN
```

**Success Indicator:** Model responds with a message (takes 30-60s first time)

---

## STEP 2: Create Simple Test Task

**Create test task file:**

**Windows:**
```batch
echo # Test Task: Gold Tier Validation > memory\Needs_Action\test_e2e.md
echo. >> memory\Needs_Action\test_e2e.md
echo Please write "GOLD_TIER_SUCCESS" to memory/Done/e2e_result.txt and move this task to Done/ >> memory\Needs_Action\test_e2e.md
```

**Linux/macOS:**
```bash
cat > memory/Needs_Action/test_e2e.md << 'EOF'
# Test Task: Gold Tier Validation

Please write "GOLD_TIER_SUCCESS" to memory/Done/e2e_result.txt
and move this task to Done/
EOF
```

**Verify task created:**
```bash
# Windows
type memory\Needs_Action\test_e2e.md

# Linux/macOS
cat memory/Needs_Action/test_e2e.md
```

---

## STEP 3: Run Orchestrator or Ralph Loop

**Option A: Using Auto-Start Script (RECOMMENDED)**

**Windows:**
```batch
start_gold_tier.bat
```

**Linux/macOS:**
```bash
chmod +x start_gold_tier.sh
./start_gold_tier.sh
```

**Option B: Manual Execution**

**Terminal 3 (NEW terminal):**
```bash
# Navigate to Gold Tier directory
cd path/to/Gold_Tier_AI_Employee

# Run orchestrator once
python orchestrator/main_orchestrator.py --once
```

**What to Expect:**
```
[Ralph Loop] Processing task (max 15 iterations)...
[Orchestrator] Processing task: test_e2e.md
[Ralph Loop] Task completion phrase detected!
[Orchestrator] Task completed: test_e2e.md
```

**Estimated Time:** 1-3 minutes (first run takes longer)

---

## STEP 4: Check Done Folder & Logs

**Check Done Folder:**
```bash
# Windows
dir memory\Done\

# Linux/macOS
ls -la memory/Done/
```

**Expected Output:**
```
e2e_result.txt
test_e2e.md
```

**Verify Result Content:**
```bash
# Windows
type memory\Done\e2e_result.txt

# Linux/macOS
cat memory/Done/e2e_result.txt
```

**Expected Content:**
```
GOLD_TIER_SUCCESS
```

**Check Logs:**
```bash
# Windows
type memory\Logs\2026-03-07.json | findstr "ralph_loop_complete"

# Linux/macOS
grep "ralph_loop_complete" memory/Logs/2026-03-07.json
```

**Expected Log Entry:**
```json
{
  "timestamp": "2026-03-07T...",
  "action_type": "ralph_loop_complete",
  "result": "success",
  "details": {
    "task_id": "...",
    "iterations": 1
  }
}
```

---

## STEP 5: Test One MCP (Twitter Post Stub)

**Create Twitter test task:**

**Windows:**
```batch
echo # Test Task: Twitter Post > memory\Needs_Action\test_twitter.md
echo. >> memory\Needs_Action\test_twitter.md
echo Post a tweet saying "Gold Tier AI Employee is working!" using the Twitter MCP >> memory\Needs_Action\test_twitter.md
```

**Linux/macOS:**
```bash
cat > memory/Needs_Action/test_twitter.md << 'EOF'
# Test Task: Twitter Post

Post a tweet saying "Gold Tier AI Employee is working!"
using the Twitter MCP in stub mode (no actual post).
EOF
```

**Run Test:**
```bash
python orchestrator/main_orchestrator.py --once
```

**Expected Results:**
- Task completes in 1-2 minutes
- Log shows: `tool_execution: post_to_twitter`
- Task moves to `memory/Done/`
- In stub mode, no actual tweet is sent

**Verify Twitter MCP was called:**
```bash
# Windows
type memory\Logs\2026-03-07.json | findstr "post_to_twitter"

# Linux/macOS
grep "post_to_twitter" memory/Logs/2026-03-07.json
```

---

## SUCCESS CRITERIA

### ✅ Test Passes If:

1. ✅ Task moves from `Needs_Action/` to `Done/`
2. ✅ Result file created with correct content
3. ✅ Log shows "ralph_loop_complete" with success
4. ✅ Twitter MCP tool called (log entry exists)
5. ✅ No timeout errors in logs

### ❌ Test Fails If:

1. ❌ Task stuck in `Needs_Action/`
2. ❌ Timeout errors in logs
3. ❌ No result file created
4. ❌ "Ollama timeout" errors

---

## TROUBLESHOOTING

### Issue: "Ollama timeout" errors

**Solution:**
```bash
# Make sure model is preloaded
ollama run llama3.2

# Check .env timeout
cat .env | grep OLLAMA_TIMEOUT
# Should be: OLLAMA_TIMEOUT=600
```

### Issue: Task stuck in Needs_Action

**Solution:**
```bash
# Check orchestrator is running
ps aux | grep orchestrator

# Manually run once
python orchestrator/main_orchestrator.py --once
```

### Issue: No Done folder

**Solution:**
```bash
# Create folder structure
mkdir -p memory/Done
mkdir -p memory/Needs_Action
mkdir -p memory/Logs
```

---

## QUICK VALIDATION COMMANDS

**All-in-one check:**

**Windows:**
```batch
@echo off
echo Checking Gold Tier status...
echo.
echo Task in Needs_Action:
dir /B memory\Needs_Action\*.md 2>nul | find /C ".md"
echo.
echo Files in Done:
dir /B memory\Done\* 2>nul | find /C "."
echo.
echo Recent logs:
powershell -Command "Get-Content memory\Logs\2026-03-07.json -Tail 5"
```

**Linux/macOS:**
```bash
#!/bin/bash
echo "Checking Gold Tier status..."
echo ""
echo "Tasks in Needs_Action:"
ls -1 memory/Needs_Action/*.md 2>/dev/null | wc -l
echo ""
echo "Files in Done:"
ls -1 memory/Done/* 2>/dev/null | wc -l
echo ""
echo "Recent logs:"
tail -5 memory/Logs/2026-03-07.json 2>/dev/null
```

---

## NEXT STEPS AFTER SUCCESS

If all tests pass:

1. ✅ Create more complex tasks
2. ✅ Configure real MCP credentials (Twitter, Facebook, etc.)
3. ✅ Set up background service (systemd/cron)
4. ✅ Deploy to production

---

## EXPECTED TIMELINE

| Step | Action | Time |
|------|--------|------|
| 1 | Preload Ollama | 30-60s (first run) |
| 2 | Create test task | 10s |
| 3 | Run orchestrator | 60-180s |
| 4 | Verify results | 10s |
| 5 | Test Twitter MCP | 60-120s |
| **Total** | | **3-6 minutes** |

---

*Test Plan Created: 2026-03-07*
*Gold Tier End-to-End Verification*
