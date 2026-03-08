# Gold Tier Testing - Edge Cases & Integration

## 6 Testing Edge Cases

### Edge Case 1: Ollama Server Not Running

**Scenario:** Ollama server is not available when Gold Tier starts

**Expected Behavior:**
- `ollama_client.py` should fail gracefully
- `audit_orchestrator.py` should fall back to basic briefing generation
- System should not crash

**Test:**
```bash
# Stop Ollama
pkill ollama

# Try to generate briefing
python audit_orchestrator.py --force

# Expected: Fallback briefing generated, no crash
# Output: "Generated without Ollama - detailed highlights unavailable"
```

**Verify:**
- [ ] Briefing still created
- [ ] Error logged to memory/Logs/
- [ ] No system crash

---

### Edge Case 2: Empty Done/ Folder

**Scenario:** Weekly briefing runs but /Done/ folder is empty

**Expected Behavior:**
- `audit_orchestrator.py` should handle gracefully
- Briefing should show "0 tasks completed"
- No errors or crashes

**Test:**
```bash
# Empty Done folder
rm -rf memory/Done/*
mkdir -p memory/Done

# Generate briefing
python audit_orchestrator.py --force

# Expected: Briefing with zero tasks
```

**Verify:**
- [ ] Briefing created successfully
- [ ] Shows "Completed Tasks: 0"
- [ ] No errors in logs

---

### Edge Case 3: Odoo Invoice > $1000 (High Value)

**Scenario:** User requests Odoo invoice for amount > $1000

**Expected Behavior:**
- System creates HITL request (not auto-approved)
- Warning about high value
- Requires explicit human approval

**Test:**
```bash
# Create high-value invoice request
cat > memory/Pending_Approval/test-high-value/action_payload.json << EOF
{
  "action_type": "ODOO-CREATE-INVOICE",
  "action_id": "high-value-test",
  "payload": {
    "partner_id": 123,
    "invoice_lines": [
      {
        "product_id": 456,
        "name": "Enterprise Service",
        "quantity": 1,
        "price_unit": 5000.00
      }
    ]
  }
}
EOF

# Check proposed_action.md for warning
grep -i "warning\|high value" memory/Pending_Approval/test-high-value/proposed_action.md
```

**Verify:**
- [ ] HITL request created in Pending_Approval/
- [ ] Warning about high amount in proposed_action.md
- [ ] Not auto-approved
- [ ] Requires human move to Approved/

---

### Edge Case 4: Rate Limit Exceeded

**Scenario:** System tries to send 11th email in one day (limit: 10)

**Expected Behavior:**
- System checks rate limits before action
- Action rejected if limit exceeded
- Warning logged
- Briefing mentions rate limit breach

**Test:**
```bash
# Simulate 10 sent emails (create log entries)
for i in {1..10}; do
  echo '{"timestamp": "'$(date -Iseconds)'","action_type":"mcp_email_send","result":"success"}' >> memory/Logs/$(date +%Y-%m-%d).json
done

# Try to create 11th email approval request
# (This would normally go through HITL, but rate limit should be checked first)

# Check briefing for rate limit warning
python audit_orchestrator.py --force
grep -i "rate limit" memory/Briefings/*.md
```

**Verify:**
- [ ] Rate limit checked before execution
- [ ] 11th action rejected or deferred
- [ ] Warning logged
- [ ] Briefing mentions rate limit

---

### Edge Case 5: Concurrent HITL Approvals

**Scenario:** Multiple approval folders moved to Approved/ simultaneously

**Expected Behavior:**
- `approval_executor.py` processes all approvals
- No race conditions
- All actions logged correctly
- All moved to Done/ after execution

**Test:**
```bash
# Create 3 simultaneous approval requests
for i in 1 2 3; do
  mkdir -p memory/Pending_Approval/test-concurrent-$i
  cp test_approval_request.json memory/Pending_Approval/test-concurrent-$i/action_payload.json
done

# Move all to Approved simultaneously
mv memory/Pending_Approval/test-concurrent-* memory/Approved/

# Check processing
ls memory/Done/ | grep test-concurrent
```

**Verify:**
- [ ] All 3 approvals processed
- [ ] No errors or conflicts
- [ ] All logged correctly
- [ ] All moved to Done/

---

### Edge Case 6: Malformed action_payload.json

**Scenario:** HITL approval folder has invalid JSON in action_payload.json

**Expected Behavior:**
- `approval_executor.py` detects malformed JSON
- Moves folder to failed/ or logs error
- Continues processing other approvals
- Does not crash

**Test:**
```bash
# Create approval with bad JSON
mkdir -p memory/Approved/test-bad-json
echo '{invalid json content}' > memory/Approved/test-bad-json/action_payload.json

# Run approval executor (or wait for poll)
python orchestrator/approval_executor.py

# Check for error handling
```

**Verify:**
- [ ] Error detected and logged
- [ ] Folder moved to Failed/ or error logged
- [ ] Executor continues running
- [ ] No crash

---

## Integration Test Matrix

| Component | Test | Command | Expected Result |
|-----------|------|---------|-----------------|
| **Ollama** | Connection test | `python ollama_client.py` | ✅ Success response |
| **Ollama** | Tool calling | (manual test with tools) | ✅ Tools called correctly |
| **Logging** | JSON logging | `python logging_middleware.py` | ✅ JSONL file created |
| **Logging** | Decorator test | (run decorated function) | ✅ Execution logged |
| **Odoo MCP** | Health check | `python mcp_servers/odoo_mcp/__init__.py` | ✅ Stub mode working |
| **Odoo MCP** | Invoice validation | (test with invalid data) | ✅ Validation errors returned |
| **Orchestrator** | Briefing generation | `python audit_orchestrator.py --force` | ✅ Briefing created |
| **Orchestrator** | Empty Done folder | `rm -rf memory/Done/* && python audit_orchestrator.py --force` | ✅ Briefing with 0 tasks |
| **Approval** | Email execution | (create EMAIL-SEND approval) | ✅ Email sent (DRY_RUN) |
| **Approval** | Odoo execution | (create ODOO-CREATE-INVOICE approval) | ✅ Draft invoice created |
| **Approval** | Concurrent approvals | (move multiple folders) | ✅ All processed |
| **Approval** | Bad JSON | (create invalid JSON) | ✅ Error handled |
| **Rate Limit** | Email limit | (send 11 emails) | ✅ 11th rejected |

---

## Silver Tier Compatibility Verification

### Critical Paths to Test

1. **Watcher → Inbox → Processing → Done**
   ```bash
   # Drop file in Watched_Folder
   echo "# Test task" > memory/Watched_Folder/test.md

   # Verify: File appears in Done/ after processing
   ls memory/Done/ | grep test
   ```

2. **Gmail Watcher → Inbox → Processing**
   ```bash
   # Start Gmail watcher
   python watchers/run_watchers.py --gmail

   # Send test email

   # Verify: Email appears in Inbox/ then Done/
   ```

3. **HITL Flow (Email)**
   ```bash
   # Create email approval request
   # Move to Approved/
   # Verify: Email executed via approval_executor.py
   ```

4. **Scheduler → Briefing**
   ```bash
   # Wait for Sunday 23:00 or use --force
   python audit_orchestrator.py --force

   # Verify: Briefing created in memory/Briefings/
   ```

---

## Pre-Flight Checklist

Before deploying Gold Tier to production:

### Environment Setup
- [ ] Ollama installed and running: `ollama serve`
- [ ] Ollama model pulled: `ollama pull llama3.2`
- [ ] Python dependencies installed: `pip install -r requirements.txt`
- [ ] .env file configured with all settings
- [ ] All memory directories created

### Testing Complete
- [ ] All 6 edge cases tested
- [ ] Integration test matrix passed
- [ ] Silver Tier compatibility verified
- [ ] No regressions in existing features

### Configuration Verified
- [ ] Ollama connection working
- [ ] Rate limits configured correctly
- [ ] HITL approval paths working
- [ ] Logging to JSON files working
- [ ] Weekly briefing scheduled correctly

### Documentation
- [ ] Business_Goals.md created/updated
- [ ] Company_Handbook.md updated with Gold rules
- [ ] Dashboard.md updated with Gold metrics
- [ ] All new code documented

### Safety Checks
- [ ] DRY_RUN mode tested
- [ ] HITL approval flow tested
- [ ] Rate limiting tested
- [ ] Error handling verified
- [ ] Logging verified for all actions

---

## Rollback Plan

If Gold Tier causes issues:

1. **Stop Gold Tier processes**
   ```bash
   pkill -f approval_executor
   pkill -f audit_orchestrator
   ```

2. **Revert to Silver Tier**
   ```bash
   cd ..
   mv Gold_Tier_AI_Employee Gold_Tier_AI_Employee_BROKEN
   cp -r silver_tier Gold_Tier_AI_Employee
   ```

3. **Restore from backup**
   ```bash
   # Restore memory/ from last known good state
   cp -r memory/backup/* memory/
   ```

4. **Verify Silver working**
   ```bash
   cd Gold_Tier_AI_Employee
   python orchestrator/approval_executor.py
   ```

---

## Performance Benchmarks

Expected performance for Gold Tier:

| Operation | Target | Acceptable |
|-----------|--------|------------|
| Ollama API call | <5s | <10s |
| Task processing | <10s | <30s |
| HITL execution | <5s | <15s |
| Briefing generation | <60s | <120s |
| Log write | <0.1s | <1s |

Monitor these metrics and optimize if consistently exceeding "Acceptable" thresholds.

---

## Troubleshooting Guide

### Issue: Ollama calls timing out

**Symptoms:** Tasks taking >30s, timeouts in logs

**Solutions:**
1. Check Ollama is running: `ps aux | grep ollama`
2. Check Ollama logs: `ollama logs`
3. Try smaller model: `OLLAMA_MODEL=llama3.2:1b`
4. Increase timeout: `OLLAMA_TIMEOUT=300`

### Issue: Briefing not generating

**Symptoms:** No briefing in memory/Briefings/

**Solutions:**
1. Check if today is briefing day: `date +%A`
2. Force generation: `python audit_orchestrator.py --force`
3. Check logs: `cat memory/Logs/$(date +%Y-%m-%d).json | grep briefing`
4. Verify Ollama connection: `python ollama_client.py`

### Issue: Odoo MCP not working

**Symptoms:** Invoice creation fails

**Solutions:**
1. Verify stub mode: `grep ODOO_STUB_MODE .env`
2. Test Odoo connection: `python mcp_servers/odoo_mcp/__init__.py`
3. Check Odoo is running: `curl http://localhost:8069`
4. Review logs: `grep odoo memory/Logs/*.json`

### Issue: Rate limits not working

**Symptoms:** More actions allowed than configured

**Solutions:**
1. Verify limits in .env: `grep MAX_ .env`
2. Check today's log count: `wc -l memory/Logs/$(date +%Y-%m-%d).json`
3. Restart approval_executor to reload config
4. Check if log files are being rotated correctly

---

## Success Criteria

Gold Tier is successful when:

- ✅ All Silver Tier features still work
- ✅ Ollama successfully replaces Claude Code for reasoning
- ✅ Weekly briefings generated automatically
- ✅ All actions logged to JSON files
- ✅ Odoo stub can create draft invoices
- ✅ HITL approval flow works for all actions
- ✅ Rate limits enforced correctly
- ✅ System handles all 6 edge cases gracefully
- ✅ Performance meets benchmarks
- ✅ Documentation complete and accurate

---

*Gold Tier Testing Guide - Version 1.0*
*Last Updated: 2026-03-05*
*Status: Ready for Testing*
