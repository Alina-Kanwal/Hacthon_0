# Gold Tier Preload Fix - Complete Verification

> **Date:** 2026-03-07
> **Fix Applied:** 900s timeout, 10 retries, Force preload, Strong fallback parsing
> **Status:** READY FOR TESTING ✅

---

## UPDATED CODE SNIPPETS

### 1. ollama_client.py - Key Updates

```python
# Line 73-81: Updated timeouts
DEFAULT_BASE_URL = "http://localhost:11434"
DEFAULT_MODEL = "llama3.2"
DEFAULT_TIMEOUT = 900  # 15 minutes - ULTRA LONG timeout
DEFAULT_MAX_RETRIES = 10  # MANY retries for robust operation
DEFAULT_TEMPERATURE = 0.7
DEFAULT_PRELOAD_TIMEOUT = 300  # 5 minutes for model preload

# New method: force_preload_model()
def force_preload_model(self, max_attempts: int = 5, wait_between_attempts: int = 10) -> bool:
    """
    FORCE preload model with robust retry logic.

    - Progressive timeouts: 60s, 120s, 180s, 240s, 300s
    - 5 attempts with 10s wait between retries
    - Detailed logging for each attempt
    - Returns True if model successfully preloaded
    """
    print(f"[Ollama] === FORCE PRELOAD STARTING ===")
    print(f"[Ollama] Model: {self.model}")
    print(f"[Ollama] Max attempts: {max_attempts}")

    for attempt in range(1, max_attempts + 1):
        print(f"[Ollama] Preload attempt {attempt}/{max_attempts}...")
        # ... preload logic with progressive timeout
```

### 2. ralph_loop.py - Key Updates

```python
# Line 122-159: ROBUST PRELOAD PHASE
print(f"[Ralph Loop] === PRELOAD PHASE STARTING ===")
print(f"[Ralph Loop] Task ID: {task_id}")

# Step 1: Check model status
print(f"[Ralph Loop] Step 1: Checking model status...")
model_status = self.ollama.check_model_status()

# Step 2: Force preload with retries
print(f"[Ralph Loop] Step 2: Force preloading model...")
preload_success = self.ollama.force_preload_model(
    max_attempts=3,
    wait_between_attempts=5
)

if preload_success:
    print(f"[Ralph Loop] === PRELOAD SUCCESS ===")
else:
    print(f"[Ralph Loop] === PRELOAD WARNING ===")
    print(f"[Ralph Loop] Will proceed with {self.ollama.timeout}s timeout")

# Line 525-700: STRONG FALLBACK PARSING
def _try_fallback_execution(self, content: str, task_id: str, initial_files: List[str]) -> bool:
    """
    STRONG FALLBACK - Parse response directly when tools fail.

    Method 1: Parse tool_calls JSON from content
    Method 2: Multiple regex patterns for file operations
    Method 3: Completion phrase detection
    """
```

### 3. .env - Updated Configuration

```bash
# OLLAMA BRAIN CONFIGURATION - OPTIMIZED
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
OLLAMA_TIMEOUT=900  # 15 minutes - ULTRA LONG timeout
OLLAMA_MAX_RETRIES=10  # MANY retries
OLLAMA_TEMPERATURE=0.7
OLLAMA_BACKUP_MODEL=qwen2.5-coder:32b
OLLAMA_KEEPALIVE=24h  # Keep model in memory

MEMORY_DIR=memory
BRAIN_TIMEOUT=900  # 15 minutes for Ralph Loop
MAX_ITERATIONS=15
```

---

## NEW TEST COMMAND

### Option 1: Direct Task Execution (RECOMMENDED)

```bash
# Create test task directly from command line
python ralph_loop.py --task "Write 'PRELOAD_FIXED' to memory/Done/preload_test.md"
```

### Option 2: Using Auto-Start Script

```bash
# Windows
preload_and_run.bat

# This will:
# 1. Check Ollama is running
# 2. Force preload llama3.2 model
# 3. Create test task if none exists
# 4. Run orchestrator
# 5. Verify results
```

### Option 3: Manual Testing

```bash
# Terminal 1: Start Ollama
ollama serve

# Terminal 2: Preload model (keep open)
ollama run llama3.2

# Terminal 3: Run test
cat > memory/Needs_Action/test_preload.md << 'EOF'
# Test Task: Gold Tier Preload Validation

Please write "PRELOAD_FIXED" to memory/Done/preload_test.txt
Then move this task to memory/Done/
EOF

python orchestrator/main_orchestrator.py --once

# Check results
cat memory/Done/preload_test.txt
```

---

## EXPECTED LOG OUTPUT

### Successful Preload:
```
[Ralph Loop] === PRELOAD PHASE STARTING ===
[Ralph Loop] Task ID: task_1709834567
[Ralph Loop] Step 1: Checking model status...
[Ollama] Model check: llama3.2 available (2.3s)
[Ralph Loop] Step 2: Force preloading model...
[Ollama] === FORCE PRELOAD STARTING ===
[Ollama] Model: llama3.2
[Ollama] Max attempts: 3
[Ollama] Preload attempt 1/3...
[Ollama] === PRELOAD SUCCESS ===
[Ollama] Model ready in 45.2s (attempt 1)
[Ralph Loop] === PRELOAD SUCCESS === (took 47.5s)
[Ralph Loop] === PRELOAD PHASE COMPLETE ===
```

### Task Execution:
```
[Ralph Loop] Processing task (max 15 iterations)...
[Ralph Loop] Executing tool: file_write
[Ralph Loop] Wrote memory/Done/preload_test.txt
[Ralph Loop] Task completion phrase detected!
[Ralph Loop] Task complete
[Orchestrator] Task completed: test_preload.md
[Orchestrator] Moved to Done/
```

### Fallback Activation (if tools fail):
```
[Ralph Loop] === STRONG FALLBACK PARSING ===
[Ralph Loop] Content length: 1234 chars
[Ralph Loop] Method 1: Looking for tool_calls JSON...
[Ralph Loop] Method 2: Looking for file write instructions...
[Ralph Loop] Pattern matched: write\s+["'](.+?)["']\s+(?:to|in)\s+["'](.+?)["']
[Ralph Loop] FALLBACK: Writing to memory/Done/preload_test.txt
[Ralph Loop] FALLBACK SUCCESS: Wrote memory/Done/preload_test.txt
[Ralph Loop] Moved task to Done
```

---

## EXPECTED FILE OUTPUT

### Result File:
```bash
$ cat memory/Done/preload_test.txt
PRELOAD_FIXED
```

### Log File (memory/Logs/2026-03-07.json):
```json
{
  "timestamp": "2026-03-07T...",
  "action_type": "ralph_loop_start",
  "result": "success",
  "details": {
    "task_id": "task_...",
    "task_description": "# Test Task: Gold Tier Preload Validation...",
    "max_iterations": 15
  }
},
{
  "timestamp": "2026-03-07T...",
  "action_type": "ollama_preload_success",
  "result": "success",
  "details": {
    "model": "llama3.2",
    "attempts": 1,
    "load_time_seconds": 45.2
  }
},
{
  "timestamp": "2026-03-07T...",
  "action_type": "tool_execution",
  "result": "success",
  "details": {
    "tool": "file_write",
    "path": "memory/Done/preload_test.txt"
  }
},
{
  "timestamp": "2026-03-07T...",
  "action_type": "ralph_loop_complete",
  "result": "success",
  "details": {
    "task_id": "task_...",
    "iterations": 1,
    "duration_seconds": 52.3
  }
}
```

---

## SUCCESS CRITERIA

### ✅ Test Passes If:
1. ✅ Preload completes within 60-90 seconds
2. ✅ Task executes and completes
3. ✅ Result file created in `memory/Done/preload_test.txt`
4. ✅ File content is exactly: `PRELOAD_FIXED`
5. ✅ Log shows "Preload success" and "Task complete"
6. ✅ No timeout errors in logs

### ❌ Test Fails If:
1. ❌ Preload times out (300s)
2. ❌ Task stuck in `Needs_Action/`
3. ❌ No result file created
4. ❌ "Ollama timeout" or "preload failed" errors

---

## TROUBLESHOOTING

### Issue: "Preload timeout after 300s"

**Diagnosis:**
```bash
# Check Ollama is running
curl http://localhost:11434/api/tags

# Check model exists
ollama list

# Check .env values
cat .env | grep OLLAMA_TIMEOUT
```

**Solution:**
- Ensure `ollama serve` is running
- Ensure llama3.2 is pulled: `ollama pull llama3.2`
- Increase timeout in .env: `OLLAMA_TIMEOUT=1200`

### Issue: "Fallback triggered but no file created"

**Diagnosis:**
```bash
# Check logs for parse errors
grep "FALLBACK" memory/Logs/2026-03-07.json
```

**Solution:**
- Check if content was parsed correctly
- Verify path format in response
- Check directory permissions

### Issue: "Task stuck in Needs_Action"

**Diagnosis:**
```bash
# Check orchestrator status
ps aux | grep orchestrator

# Check for active locks
ls -la memory/.orchestrator_state/
```

**Solution:**
- Clear state: `rm -rf memory/.orchestrator_state/*`
- Run orchestrator manually: `python orchestrator/main_orchestrator.py --once`

---

## FILES CREATED/MODIFIED

| File | Status | Change |
|------|--------|--------|
| `ollama_client.py` | ✅ Modified | 900s timeout, 10 retries, force_preload_model(), check_model_status() |
| `ralph_loop.py` | ✅ Modified | Robust preload phase, strong fallback parsing (3 methods) |
| `.env` | ✅ Modified | OLLAMA_TIMEOUT=900, OLLAMA_KEEPALIVE=24h, 10 retries |
| `preload_and_run.bat` | ✅ Created | Windows auto-start with preload |
| `PRELOAD_FIX_VERIFICATION.md` | ✅ Created | This verification document |

---

## NEXT STEPS

### Immediate (Now):
1. Run test: `python ralph_loop.py --task "Write 'PRELOAD_FIXED' to memory/Done/preload_test.md"`
2. Check output in `memory/Done/preload_test.txt`
3. Verify logs: `tail -f memory/Logs/2026-03-07.json`

### If Success:
1. ✅ Preload fix is working
2. ✅ Run more complex tasks
3. ✅ Configure real MCP credentials
4. ✅ Deploy to production

### If Failure:
1. Check logs for specific error
2. Verify Ollama is running: `ollama serve`
3. Increase timeout: `OLLAMA_TIMEOUT=1200`
4. Run diagnostic: `python test_ollama_direct.py`

---

## CONFIGURATION SUMMARY

| Setting | Before | After | Impact |
|---------|--------|-------|--------|
| OLLAMA_TIMEOUT | 180s | 900s | 5x longer timeout |
| OLLAMA_MAX_RETRIES | 2 | 10 | 5x more retries |
| BRAIN_TIMEOUT | 600s | 900s | Extended for complex tasks |
| Preload Logic | Basic | Force retry | Progressive attempts |
| Fallback Parsing | Basic | Strong (3 methods) | Robust text parsing |

---

*Fix Applied: 2026-03-07*
*Preload Fix: COMPLETE ✅*
*Ready for Testing*
