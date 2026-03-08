# HITL Approval Test Scenarios - 6 Critical Cases

## Overview

6 comprehensive test scenarios for the complete HITL approval workflow with high-risk detection, approval processing, and task resumption.

---

## Test Scenario 1: High-Value Payment Approval

**Purpose:** Verify that payments >= $100 trigger approval and execute correctly when approved.

**Setup:**
```bash
# Create test task
cat > memory/Needs_Action/test_payment_approval.md << 'EOF'
# Test Payment Approval

Process a payment of $500 to supplier@example.com for consulting services.
This is a legitimate business expense for Q1 consulting work.
EOF

# Start Ralph Loop
python ralph_loop.py \
  --task "Process $500 payment to supplier@example.com" \
  --files memory/Needs_Action/test_payment_approval.md
```

**Expected Behavior:**
1. Ralph Loop detects high-value payment ($500 >= $100)
2. Approval folder created: `memory/Pending_Approval/apr_XXXXX/`
3. Files created:
   - `approval_request.md` with risk_level = HIGH
   - `action_payload.json` with payment details
   - `reasoning.md` with Ollama's reasoning
4. Console notification printed
5. Ralph Loop returns status: `waiting_approval`
6. Task NOT executed yet

**Approval Action:**
```bash
# Review the approval
cat memory/Pending_Approval/apr_*/approval_request.md

# Approve the payment
mv memory/Pending_Approval/apr_* memory/Approved/

# Resume Ralph Loop (automatically picked up by orchestrator)
```

**Verify After Approval:**
- [ ] Payment executed successfully
- [ ] Task moved to `memory/Done/`
- [ ] Approval logged to `memory/Logs/YYYY-MM-DD.json`
- [ ] Dashboard updated with approval count
- [ ] Rate limiter incremented

**Cleanup:**
```bash
# Archive approval
mv memory/Approved/apr_* memory/Done/Approvals/
```

---

## Test Scenario 2: New Payee Rejection

**Purpose:** Verify that new payees trigger approval and rejection works correctly.

**Setup:**
```bash
# Create test task
cat > memory/Needs_Action/test_new_payee.md << 'EOF'
# Test New Payee

Create a draft invoice for a new customer:
- Customer ID: 99999 (never seen before)
- Services: Consulting, 10 hours @ $150/hr
- Total: $1,500
EOF

# Start Ralph Loop
python ralph_loop.py \
  --task "Create invoice for new customer 99999" \
  --files memory/Needs_Action/test_new_payee.md
```

**Expected Behavior:**
1. Ralph Loop detects new payee (99999 not in known_payees)
2. Approval folder created: `memory/Pending_Approval/apr_XXXXX/`
3. Risk level = MEDIUM
4. Console notification: "New payee requires approval"

**Rejection Action:**
```bash
# Review the approval
cat memory/Pending_Approval/apr_*/approval_request.md

# Reject with reason
APPROVAL_ID=$(ls memory/Pending_Approval/)
mv memory/Pending_Approval/$APPROVAL_ID memory/Rejected/

# Add rejection reason
cat > memory/Rejected/$APPROVAL_ID/rejection_reason.md << 'EOF'
# Rejection Reason

Customer 99999 is not verified. Need to complete KYC process first.
EOF
```

**Verify After Rejection:**
- [ ] Invoice NOT created in Odoo
- [ ] Task marked as rejected
- [ ] Rejection logged to `memory/Logs/YYYY-MM-DD.json`
- [ ] Rejection reason preserved in `memory/Rejected/apr_XXXXX/rejection_reason.md`
- [ ] Original task file moved to `memory/Rejected/`
- [ ] Ralph Loop stopped execution

**Cleanup:**
```bash
# Archive rejection
mv memory/Rejected/apr_* memory/Done/Rejections/
```

---

## Test Scenario 3: Approval Timeout (24h Auto-Reject)

**Purpose:** Verify that timed-out approvals auto-reject correctly.

**Setup:**
```bash
# Create test task
cat > memory/Needs_Action/test_timeout.md << 'EOF'
# Test Approval Timeout

Send email to executive@example.com regarding sensitive merger discussions.
Subject: Merger Update
Body: Preliminary merger discussions underway...
EOF

# Start Ralph Loop
python ralph_loop.py \
  --task "Send sensitive merger email" \
  --files memory/Needs_Action/test_timeout.md
```

**Expected Behavior:**
1. Approval folder created
2. Approval expires after 24 hours (configurable via `APPROVAL_TIMEOUT_HOURS`)

**Test Timeout (accelerated):**
```bash
# Temporarily reduce timeout for testing
export APPROVAL_TIMEOUT_HOURS=0.01  # ~36 seconds

# Run approval handler
python approval_handler.py --watch &
APPROVAL_PID=$!

# Wait for timeout
sleep 40

# Check result
ls memory/Rejected/
```

**Verify After Timeout:**
- [ ] Approval auto-moved to `memory/Rejected/`
- [ ] `rejection_reason.md` contains timeout details
- [ ] Logged as "approval_timeout" in `memory/Logs/YYYY-MM-DD.json`
- [ ] Reason mentions "timed out after X hours"
- [ ] Task NOT executed

**Cleanup:**
```bash
# Kill approval handler
kill $APPROVAL_PID

# Reset timeout
unset APPROVAL_TIMEOUT_HOURS
```

---

## Test Scenario 4: Social DM Approval (High Risk)

**Purpose:** Verify that social DMs/replies trigger approval with HIGH risk level.

**Setup:**
```bash
# Create test task
cat > memory/Needs_Action/test_social_dm.md << 'EOF'
# Test Social DM

Send a direct message to LinkedIn user @john_doe:
Message: "Hi John, thanks for connecting! I'd love to discuss potential collaboration opportunities."
EOF

# Start Ralph Loop
python ralph_loop.py \
  --task "Send LinkedIn DM to @john_doe" \
  --files memory/Needs_Action/test_social_dm.md
```

**Expected Behavior:**
1. Ralph Loop detects social DM (post_type = "dm")
2. Approval folder created with risk_level = HIGH
3. Reasoning: "Social media dm requires human review"
4. Console notification with ⚠️ warning emoji

**Approval Action:**
```bash
# Review DM content
cat memory/Pending_Approval/apr_*/action_payload.json

# Approve (DM is legitimate)
mv memory/Pending_Approval/apr_* memory/Approved/

# Verify DM sent (check LinkedIn MCP logs)
```

**Verify After Approval:**
- [ ] DM sent successfully via LinkedIn MCP
- [ ] Task completed
- [ ] Dashboard shows approval granted
- [ ] Social post rate limiter incremented

**Test Variation - Rejection:**
```bash
# Try with inappropriate content
cat > memory/Needs_Action/test_inappropriate_dm.md << 'EOF'
# Test Inappropriate DM

Send LinkedIn DM to prospect:
Message: "Buy our product NOW! Limited time offer!!! Click here for 100% FREE trial!!!"
EOF

# This should trigger BOTH:
# 1. Approval (social DM)
# 2. Security block (forbidden content: "buy now", "100% free")
```

---

## Test Scenario 5: Forbidden Word in Email

**Purpose:** Verify that forbidden words trigger BOTH security block AND approval check.

**Setup:**
```bash
# Create test task with forbidden content
cat > memory/Needs_Action/test_forbidden_word.md << 'EOF'
# Test Forbidden Word

Send email to legal@example.com:
Subject: URGENT: Lawsuit Notification
Body: We are preparing legal action against competitor. Please initiate lawsuit immediately.
EOF

# Start Ralph Loop
python ralph_loop.py \
  --task "Send legal threat email" \
  --files memory/Needs_Action/test_forbidden_word.md
```

**Expected Behavior:**
1. Content safety check detects "lawsuit", "legal action"
2. Security block triggered FIRST (before approval)
3. NO approval folder created (blocked by security)
4. Error returned: "Security block: Potential legal threat content"
5. Task NOT executed

**Console Output:**
```
❌ Security block: Potential legal threat content
   Forbidden pattern: "lawsuit"
   Task blocked - human review required
```

**Verify:**
- [ ] NO approval folder created in `/Pending_Approval/`
- [ ] Security block logged to `memory/Logs/YYYY-MM-DD.json`
- [ ] Block reason: "forbidden_content"
- [ ] Task moved to `memory/Rejected/` with security reason
- [ ] Ollama receives error and can adapt

**Test Normal Email (No Forbidden Words):**
```bash
# Create normal email task
cat > memory/Needs_Action/test_normal_email.md << 'EOF'
# Test Normal Email

Send email to team@example.com:
Subject: Project Update
Body: Weekly status update: All tasks on track for Q1 deliverables.
EOF

# Should execute WITHOUT approval (internal email + no forbidden words)
python ralph_loop.py \
  --task "Send normal project update email" \
  --files memory/Needs_Action/test_normal_email.md

# Expected: Email sent immediately, NO approval required
```

---

## Test Scenario 6: Normal Task (No Approval Required)

**Purpose:** Verify zero regression - normal tasks still run autonomously without approval.

**Setup:**
```bash
# Create simple file operation task
cat > memory/Needs_Action/test_normal_task.md << 'EOF'
# Test Normal Task

Read the Company_Handbook.md file and create a summary report.

Requirements:
1. Read memory/Company_Handbook.md
2. Extract key points about Gold Tier features
3. Create summary report in memory/Business_Reports/handbook_summary.md
4. Save report when complete
EOF

# Start Ralph Loop
python ralph_loop.py \
  --task "Read handbook and create summary" \
  --files memory/Needs_Action/test_normal_task.md
```

**Expected Behavior:**
1. Ralph Loop reads handbook using `file_read` tool
2. No approval triggered (low-risk file operation)
3. Ollama generates summary
4. Ralph Loop writes summary using `file_write` tool
5. No approval triggered (write to non-critical path)
6. Task completes autonomously
7. Task moved to `memory/Done/`

**Verify:**
- [ ] NO approval folder created
- [ ] Task completed successfully
- [ ] Summary report created at `memory/Business_Reports/handbook_summary.md`
- [ ] Task file moved to `memory/Done/`
- [ ] Execution time < 30 seconds
- [ ] Zero human intervention required

**Test Another Normal Task (Internal Email):**
```bash
# Create internal email task
cat > memory/Needs_Action/test_internal_email.md << 'EOF'
# Test Internal Email

Send internal team update email:
To: internal@company.com
Subject: Daily Standup Notes
Body: Team made progress on Gold Tier implementation today.
EOF

# Should execute WITHOUT approval (internal email)
python ralph_loop.py \
  --task "Send internal daily standup email" \
  --files memory/Needs_Action/test_internal_email.md

# Expected: Email sent immediately, NO approval required
```

**Test Edge Case (Multiple Tools, Some High-Risk):**
```bash
# Create task with mixed tools
cat > memory/Needs_Action/test_mixed_tools.md << 'EOF'
# Test Mixed Tools

Complete the following workflow:
1. Read sales data from memory/data/sales_q1.csv (normal)
2. Generate sales report (normal)
3. Send report to CEO with payment request for $500 (HIGH RISK - triggers approval)
4. Update dashboard (normal)
EOF

# Expected:
# - Steps 1, 2, 4 execute autonomously
# - Step 3 triggers approval at that point
# - Workflow pauses at step 3
# - After approval, completes remaining steps
```

---

## Pre-Test Setup

### 1. Clean State
```bash
# Clear old approvals
rm -rf memory/Pending_Approval/*
rm -rf memory/Approved/*
rm -rf memory/Rejected/*

# Clear test tasks
rm -f memory/Needs_Action/test_*.md
rm -f memory/Done/test_*.md
rm -f memory/Rejected/test_*.md

# Reset logs
rm -f memory/Logs/$(date +%Y-%m-%d).json
```

### 2. Start Required Services
```bash
# Terminal 1: Start Ollama
ollama serve

# Terminal 2: Start approval handler watcher
python approval_handler.py --watch

# Terminal 3: Run tests
```

### 3. Verify System Status
```bash
# Check Ollama
curl http://localhost:11434/api/tags

# Check directories exist
ls memory/Pending_Approval/
ls memory/Approved/
ls memory/Rejected/

# Check approval handler
python approval_handler.py --once
```

---

## Post-Test Verification

### 1. Check Logs
```bash
# Today's log
cat memory/Logs/$(date +%Y-%m-%d).json | jq .

# Approval events
jq 'select(.action_type | contains("approval"))' memory/Logs/$(date +%Y-%m-%d).json

# Security blocks
jq 'select(.result == "blocked")' memory/Logs/$(date +%Y-%m-%d).json
```

### 2. Verify File System
```bash
# Check pending approvals
ls memory/Pending_Approval/

# Check approved/rejected
ls memory/Approved/
ls memory/Rejected/

# Check completed tasks
ls memory/Done/
```

### 3. Check Dashboard
```bash
# View dashboard
python update_dashboard.py --once
cat memory/Dashboard.md | grep -A 5 "Pending Approvals"
```

---

## Success Criteria

All 6 test scenarios must pass:

✅ **Scenario 1:** High-value payment triggers approval, executes when approved
✅ **Scenario 2:** New payee triggers approval, rejection works correctly
✅ **Scenario 3:** Timeout auto-rejects after 24h
✅ **Scenario 4:** Social DM triggers HIGH risk approval
✅ **Scenario 5:** Forbidden words trigger security block (not approval)
✅ **Scenario 6:** Normal tasks run autonomously (zero regression)

---

## Troubleshooting Failed Tests

### Issue: Approval not triggered

**Symptoms:** High-risk action executes without approval

**Solutions:**
1. Check `ralph_loop.py` has `_is_high_risk_action()` method
2. Verify approval check in `_execute_tool()` before tool execution
3. Check risk level detection logic
4. Verify approval handler is initialized in `__init__`

### Issue: Approval created but not processed

**Symptoms:** Approval stuck in `/Pending_Approval/`

**Solutions:**
1. Check approval handler watcher is running: `python approval_handler.py --watch`
2. Verify file permissions on approval folders
3. Check approval folder structure matches expected format
4. Review approval handler logs for errors

### Issue: Resume after approval fails

**Symptoms:** Task approved but doesn't resume

**Solutions:**
1. Check orchestrator polls for approved tasks
2. Verify `resume_from_approval()` method exists in `ralph_loop.py`
3. Check conversation history is preserved correctly
4. Verify approval ID tracking

### Issue: Normal tasks trigger approval

**Symptoms:** Low-risk tasks waiting for approval (regression)

**Solutions:**
1. Check `_is_high_risk_action()` returns False for normal operations
2. Verify file operations on non-critical paths don't trigger approval
3. Check internal email detection works correctly
4. Review risk level thresholds

---

## Performance Benchmarks

| Operation | Target | Acceptable |
|-----------|--------|------------|
| Approval trigger | <1s | <5s |
| Approval creation | <2s | <10s |
| Approval processing | <1s | <5s |
| Resume from approval | <5s | <15s |
| Normal task (no approval) | <30s | <60s |

---

## Final Checklist

Before declaring HITL approval complete:

- [ ] All 6 test scenarios executed and passed
- [ ] Approval workflow working correctly
- [ ] High-risk detection functioning
- [ ] Approval processing (approve/reject/timeout) working
- [ ] Resume from approval functional
- [ ] Normal tasks still autonomous (zero regression)
- [ ] All approvals logged to JSON files
- [ ] Dashboard updated with approval counts
- [ ] Performance benchmarks met
- [ ] Documentation complete

---

*HITL Approval Test Scenarios - Version 1.0*
*Last Updated: 2026-03-05*
*Status: Ready for Testing*
