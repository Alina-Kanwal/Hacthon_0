# Ralph Loop Edge Case Tests

## Overview

5 critical edge cases for the Ralph Wiggum Loop autonomous execution engine.

---

## Edge Case 1: Tool Execution Failure

**Scenario:** A tool call fails during Ralph Loop execution (e.g., file not found, permission denied)

**Expected Behavior:**
- Ralph Loop catches the error
- Returns error result to Ollama
- Ollama can decide to retry or use alternative approach
- Loop continues (doesn't crash)

**Test:**
```bash
# Create task that will fail
cat > memory/Needs_Action/test_tool_fail.md << 'EOF'
# Test Tool Failure

Read the file /nonexistent/file.txt and then create a report based on its contents.
EOF

# Run Ralph Loop
python ralph_loop.py \
  --task "Read /nonexistent/file.txt and create report" \
  --files memory/Needs_Action/test_tool_fail.md

# Expected:
# - file_read tool returns error
# - Ollama receives error in conversation
# - Ollama adapts or calls task_fail
# - File moved to Rejected/ with error details
```

**Verify:**
- [ ] Error logged to memory/Logs/
- [ ] Ollama received error message
- [ ] Loop continued after error
- [ ] Task marked as failed gracefully

---

## Edge Case 2: Max Iterations Exceeded

**Scenario:** Task requires more than 15 iterations to complete (Ollama keeps calling tools without completing)

**Expected Behavior:**
- Ralph Loop stops at 15 iterations
- Returns "incomplete" status
- Logs warning about max iterations
- Task remains in Needs_Action/ (for manual review)

**Test:**
```bash
# Create task that might loop
cat > memory/Needs_Action/test_max_iterations.md << 'EOF'
# Test Max Iterations

Perform the following steps 20 times:
1. Read memory/Dashboard.md
2. Log an action
3. Wait 1 second
4. Repeat

Do this 20 times exactly.
EOF

# Run Ralph Loop
python ralph_loop.py \
  --task "Repeat 20 times: read Dashboard, log, wait" \
  --files memory/Needs_Action/test_max_iterations.md

# Expected:
# - Loop stops at iteration 15
# - Status: "incomplete"
# - Message: "Max iterations (15) reached"
# - Task file NOT moved (stays in Needs_Action/)
```

**Verify:**
- [ ] Loop stopped at iteration 15
- [ ] Status returned as "incomplete"
- [ ] Warning logged
- [ ] Task file still in Needs_Action/
- [ ] No infinite loop

---

## Edge Case 3: HITL Approval Required

**Scenario:** Task requires sending an email, which needs HITL approval

**Expected Behavior:**
- Ralph Loop calls send_email tool
- Tool creates approval request in memory/Pending_Approval/
- Tool returns success with approval_id
- Ralph Loop marks task as complete (or waits)
- Human can review and approve

**Test:**
```bash
# Create task requiring email
cat > memory/Needs_Action/test_hitl_email.md << 'EOF'
# Test HITL Approval

Send an email to ceo@example.com with subject "Weekly Report Ready" and body "The weekly report is ready for your review. Please check the Briefings folder."
EOF

# Run Ralph Loop
python ralph_loop.py \
  --task "Send email to ceo@example.com about weekly report" \
  --files memory/Needs_Action/test_hitl_email.md

# Expected:
# - send_email tool called
# - Approval folder created: memory/Pending_Approval/EMAIL-xxxxx/
# - 3 files created in folder
# - Ralph Loop continues and completes task
# - Original task file moved to Done/
```

**Verify:**
- [ ] Approval folder created
- [ ] proposed_action.md has email details
- [ ] action_payload.json has email data
- [ ] reasoning.md has explanation
- [ ] Ralph Loop marked task complete
- [ ] Task moved to Done/
- [ ] Log shows "pending_approval"

---

## Edge Case 4: Rate Limit Exceeded

**Scenario:** Task tries to send 11th email in one day (limit: 10)

**Expected Behavior:**
- Ralph Loop calls check_rate_limit tool before send_email
- Tool returns "allowed": false with usage details
- Ollama sees rate limit in conversation
- Ollama adapts (schedules for tomorrow or alerts user)
- Task completes gracefully without exceeding limit

**Test:**
```bash
# Simulate 10 emails already sent
today=$(date +%Y-%m-%d)
for i in {1..10}; do
  echo '{"timestamp":"'$(date -Iseconds)'","action_type":"mcp_email_send","result":"success"}' >> memory/Logs/$today.json
done

# Create task that would send another email
cat > memory/Needs_Action/test_rate_limit.md << 'EOF'
# Test Rate Limit

Send an 11th email today to client@example.com about project status.
EOF

# Run Ralph Loop
python ralph_loop.py \
  --task "Send 11th email to client@example.com" \
  --files memory/Needs_Action/test_rate_limit.md

# Expected:
# - check_rate_limit tool called
# - Returns: allowed=false, used=10, limit=10
# - Ollama sees rate limit reached
# - Ollama adapts (doesn't send email, or schedules for tomorrow)
# - Task completes with note about rate limit
```

**Verify:**
- [ ] check_rate_limit called before send_email
- [ ] Tool returned "allowed": false
- [ ] Ollama received rate limit info
- [ ] 11th email NOT sent
- [ ] Task completed with explanation
- [ ] Log mentions rate limit

---

## Edge Case 5: Task File Disappears Mid-Execution

**Scenario:** Task file is deleted or moved while Ralph Loop is processing it

**Expected Behavior:**
- Ralph Loop detects file missing
- Logs error appropriately
- Continues with available information
- Doesn't crash or hang

**Test:**
```bash
# Create task
cat > memory/Needs_Action/test_file_gone.md << 'EOF'
# Test File Disappearing

This task will take a while to process. Read the Company_Handbook.md file, then wait, then try to read this file again.
EOF

# Start Ralph Loop in background
python ralph_loop.py \
  --task "Read handbook, wait, then read this file again" \
  --files memory/Needs_Action/test_file_gone.md &

RALPH_PID=$!

# Wait a bit, then delete the file
sleep 5
rm memory/Needs_Action/test_file_gone.md

# Wait for Ralph Loop to finish
wait $RALPH_PID

# Expected:
# - Ralph Loop handles missing file gracefully
# - Logs error when trying to read disappeared file
# - Continues or completes appropriately
# - Doesn't crash or hang
```

**Verify:**
- [ ] Ralph Loop didn't crash
- [ ] Error logged for missing file
- [ ] Loop completed or failed gracefully
- [ ] No hang or infinite wait

---

## Additional Edge Cases (Quick Tests)

### Edge Case 6: Empty Task File
```bash
# Create empty task
touch memory/Needs_Action/test_empty.md

# Run Ralph Loop
python ralph_loop.py \
  --task "" \
  --files memory/Needs_Action/test_empty.md

# Expected: Handles gracefully, asks for task description
```

### Edge Case 7: Very Large Task File
```bash
# Create large task file
dd if=/dev/zero of=memory/Needs_Action/test_large.md bs=1M count=10

# Run Ralph Loop
python ralph_loop.py \
  --task "Process this large file" \
  --files memory/Needs_Action/test_large.md

# Expected: Handles size limits, doesn't crash
```

### Edge Case 8: Concurrent Task Processing
```bash
# Create multiple tasks simultaneously
for i in {1..5}; do
  echo "# Concurrent Task $i: Simple test task" > memory/Needs_Action/test_concurrent_$i.md
done

# Run multiple Ralph Loops
for i in {1..5}; do
  python ralph_loop.py \
    --task "Concurrent task $i" \
    --files memory/Needs_Action/test_concurrent_$i.md &
done

# Wait for all
wait

# Expected: All processes complete independently, no conflicts
```

---

## Testing Checklist

### Before Testing
- [ ] Ollama installed and running (`ollama serve`)
- [ ] Ollama model pulled (`ollama pull llama3.2`)
- [ ] All memory directories created
- [ ] .env file configured
- [ ] Dependencies installed (`pip install watchdog python-dotenv requests`)

### Test Execution
- [ ] Edge Case 1: Tool failure tested
- [ ] Edge Case 2: Max iterations tested
- [ ] Edge Case 3: HITL approval tested
- [ ] Edge Case 4: Rate limit tested
- [ ] Edge Case 5: File disappearance tested

### After Testing
- [ ] All errors logged to memory/Logs/
- [ ] No tasks stuck in infinite loops
- [ ] File system integrity maintained
- [ ] Statistics accurate
- [ ] Ollama connection stable

---

## Troubleshooting

### Issue: Ralph Loop hangs

**Symptoms:** Loop doesn't complete, no output

**Solutions:**
1. Check Ollama is responding: `curl http://localhost:11434/api/tags`
2. Check memory/Logs/ for errors
3. Reduce MAX_ITERATIONS in .env
4. Enable verbose logging in ralph_loop.py

### Issue: Tools not being called

**Symptoms:** Ollama responds but doesn't use tools

**Solutions:**
1. Verify tool definitions are loaded: `python tool_definitions.py`
2. Check Ollama model supports tool calling (llama3.2, qwen2.5)
3. Update system prompt to emphasize tool use
4. Test with simpler task first

### Issue: HITL approvals not created

**Symptoms:** send_email called but no approval folder

**Solutions:**
1. Check memory/Pending_Approval/ exists
2. Verify write permissions
3. Check logs for tool execution errors
4. Test tool directly: `python -c "from ralph_loop import RalphLoop; r = RalphLoop(); print(r._tool_send_email({...}))"`

---

## Performance Benchmarks

| Operation | Target | Acceptable |
|-----------|--------|------------|
| Single tool call | <2s | <5s |
| Simple task (1-2 tools) | <10s | <30s |
| Complex task (5+ tools) | <30s | <60s |
| Max iterations (15) | <60s | <120s |
| Memory per task | <50MB | <100MB |

Monitor these during testing and optimize if needed.

---

## Success Criteria

Ralph Loop is successful when:

- ✅ All 5 edge cases handled gracefully
- ✅ No infinite loops or hangs
- ✅ All errors logged appropriately
- ✅ HITL approvals created correctly
- ✅ Rate limits enforced
- ✅ Tasks complete autonomously
- ✅ Ollama integration stable
- ✅ File operations work correctly
- ✅ MCP calls execute properly
- ✅ Performance meets benchmarks

---

*Ralph Loop Edge Case Tests - Version 1.0*
*Last Updated: 2026-03-05*
*Status: Ready for Testing*
