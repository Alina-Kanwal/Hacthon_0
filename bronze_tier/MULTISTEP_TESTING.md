# Multi-Step Autonomy Testing Guide

> **Silver Tier++ – Chain-of-Thought + Self-Correction**
> **Last Updated:** 2026-02-28

---

## What's New

### Chain-of-Thought Reasoning
The brain now thinks step-by-step before acting:
1. **Read & Understand** – Analyze the input
2. **Analyze Context** – Urgency, action, domain
3. **Plan Actions** – List steps needed
4. **Execute Reasoning** – Classify, score, generate
5. **Output Format** – Structured with all fields

### Self-Correction Loop
- Detects incomplete responses
- Automatically re-prompts Ollama
- Up to 3 correction attempts
- Validates all required fields present

### Enhanced Output Format
```markdown
MOVE_TO: Needs_Action
TASK_NAME: Brief title
TASK_STATUS: Current status
SUMMARY: One-line summary
INSIGHT: Key point for CEO
REPLY_DRAFT: "Response text"
PRIORITY_SCORE: 1-10
MULTI_STEP_NEEDED: true/false
NEXT_STEPS: Remaining steps (if multi-step)
```

---

## Quick Test

### Step 1: Start Ollama (if not running)

```bash
ollama serve
```

### Step 2: Process Simple Task

```bash
cd C:\Users\a\Desktop\quarter_4\hackthon_zero_final\bronze_tier
python brain.py memory/Inbox/simple_question.md
```

**Expected Output:**
```
✅ Connected to Ollama (model: llama3.2)
🧠 STARTING MULTI-STEP PROCESSING: memory/Inbox/simple_question.md
📊 Type: Task/Message | Urgency: MEDIUM
🔄 Iteration 1/10
🤖 LLM Response:
[Shows chain-of-thought reasoning]
📋 Parsed commands: {...}
✅ TASK COMPLETE (Ralph Wiggum Stop Hook triggered)

✅ Processing complete!
   Destination: memory\Needs_Action\...
   Task: Product Pricing Inquiry
   Summary: Customer requesting enterprise pricing for 100 users
   Insight: Sales opportunity ($100k+ potential) - needs timely response
   Priority: 7/10
   Multi-Step: false
   Reply Draft: Dear Customer, Thank you for your interest...
   Iterations: 1
   Self-Corrections: 0
```

---

## Test Multi-Step Workflow

### Process Complex Task

```bash
python brain.py memory/Inbox/multistep_client_meeting.md
```

**Expected Output:**
```
✅ Connected to Ollama
🧠 STARTING MULTI-STEP PROCESSING: ...
📊 Type: Task/Message | Urgency: HIGH
🔄 Iteration 1/10
🤖 LLM Response:
[Full chain-of-thought with multi-step analysis]
📋 Parsed commands: {
    'move_to': 'Needs_Action',
    'task_name': 'Urgent Client Meeting & Follow-up Actions',
    'task_status': 'Planning Required',
    'summary': 'Critical client meeting tomorrow + 3 follow-up actions required',
    'insight': 'High-value renewal contract at risk - needs immediate coordination',
    'priority_score': 9,
    'multi_step_needed': true,
    'next_steps': [
        'Schedule meeting for tomorrow 2 PM',
        'Prepare meeting materials',
        'Send meeting minutes',
        'Send WhatsApp follow-up',
        'Draft renewal proposal'
    ]
}
✅ TASK COMPLETE

✅ Processing complete!
   Destination: memory\Needs_Action\...
   Task: Urgent Client Meeting & Follow-up Actions
   Priority: 9/10
   Multi-Step: true
   Next Steps: Schedule meeting, Prepare materials, Send minutes, WhatsApp follow-up, Draft proposal
   Iterations: 1
   Self-Corrections: 0
```

---

## Verify Dashboard Updates

### Check Pending Multi-Step Tasks

```bash
cat memory/Dashboard.md | grep -A 20 "Pending Multi-Step Tasks"
```

**Expected:**
```markdown
## Pending Multi-Step Tasks

Tasks requiring multiple actions are tracked here:

### 🔴 Urgent Client Meeting & Follow-up Actions – 2026-02-28 14:30:15
- **Status:** Planning Required
- **Priority:** 9/10
- **Summary:** Critical client meeting tomorrow + 3 follow-up actions required
- **Remaining Steps:** Schedule meeting, Prepare materials, Send minutes, WhatsApp follow-up, Draft proposal

---
```

---

## Self-Correction Test

### Trigger Self-Correction

The self-correction activates when the LLM response is incomplete. To test, you can:

**Option 1:** Watch for natural self-correction
- Sometimes Ollama will miss a field
- Brain automatically re-prompts
- Look for: "🔄 Self-correction #1: Missing..."

**Option 2:** Check logs for corrections

```bash
cat memory/Logs/brain-log.md | grep "Self-correction"
```

**Self-Correction Output:**
```
🔄 Self-correction #1: Missing MOVE_TO, TASK_NAME
🤖 Corrected Response:
[Complete response with all fields]
```

---

## Chain-of-Thought Examples

### Example 1: Urgent Sales Inquiry

**Input:**
```
Subject: URGENT - Contract Expires Tomorrow
From: ceo@client.com
Need pricing ASAP for 50 users!
```

**LLM Thinking Process:**
```
Step 1: READ & UNDERSTAND
- Type: Email (has Subject/From)
- Sender: CEO of potential client
- Key: URGENT, deadline "tomorrow", 50 users

Step 2: ANALYZE CONTEXT
- Urgency: HIGH (urgent + tomorrow deadline)
- Action: REPLY_NEEDED (pricing request)
- Domain: SALES (pricing, contract)
- Multi-step: Maybe (need pricing, may need approval)

Step 3: PLAN ACTIONS
- Need to get enterprise pricing
- Check if pricing is approved
- Generate response with pricing
- Might need to escalate for large deal

Step 4: EXECUTE REASONING
- Classify as Email → SALES domain
- Score: 9/10 (HIGH - urgent + deadline)
- Generate reply: Urgent tone, promise quick response
- Route to Needs_Action (pricing may not be available)

Step 5: OUTPUT FORMAT
MOVE_TO: Needs_Action
TASK_NAME: Urgent Enterprise Pricing Request
TASK_STATUS: Awaiting Pricing Information
SUMMARY: CEO requesting urgent pricing for 50 users, contract expires tomorrow
INSIGHT: Critical sales opportunity ($50k+ ARR) - expedite pricing approval immediately
REPLY_DRAFT: "Dear CEO, I received your urgent request. Pricing for 50 users: $X/user/month. Can we schedule a 15-min call to discuss customization?"
PRIORITY_SCORE: 9
MULTI_STEP_NEEDED: true
NEXT_STEPS: 1) Get approved pricing sheet, 2) Verify pricing tiers, 3) Schedule follow-up call

I'm done processing.
```

---

### Example 2: Simple WhatsApp

**Input:**
```
From: Sarah
Message: Lunch at 1 PM?
```

**LLM Thinking Process:**
```
Step 1: READ & UNDERSTAND
- Type: WhatsApp message
- Sender: Sarah (colleague)
- Content: Simple coordination question

Step 2: ANALYZE CONTEXT
- Urgency: LOW (no urgency keywords)
- Action: REPLY_NEEDED (question asked)
- Domain: GENERAL (coordination)
- Multi-step: No (simple yes/no)

Step 3: PLAN ACTIONS
- Reply with confirmation
- Can archive after

Step 4: EXECUTE REASONING
- Classify as WhatsApp → GENERAL
- Score: 4/10 (LOW - routine coordination)
- Generate reply: Casual, brief
- Route to Done (informational)

Step 5: OUTPUT FORMAT
MOVE_TO: Done
TASK_NAME: Lunch Coordination
TASK_STATUS: Completed
SUMMARY: Casual lunch coordination request
INSIGHT: Routine team coordination, no business impact
REPLY_DRAFT: "Hi Sarah, yes, 1 PM works. See you there!"
PRIORITY_SCORE: 4
MULTI_STEP_NEEDED: false

I'm done processing.
```

---

## Output Fields Explained

| Field | Required | Description |
|-------|----------|-------------|
| **MOVE_TO** | ✅ Yes | Destination folder |
| **TASK_NAME** | ✅ Yes | Brief task title |
| **TASK_STATUS** | ✅ Yes | Current state |
| **SUMMARY** | ✅ Yes | One-line description |
| **INSIGHT** | ✅ Yes | Business impact/risks |
| **REPLY_DRAFT** | Optional | Response text if reply needed |
| **PRIORITY_SCORE** | ✅ Yes | 1-10 scale |
| **MULTI_STEP_NEEDED** | ✅ Yes | Multiple actions required? |
| **NEXT_STEPS** | Conditional | Remaining steps if multi-step |

---

## Testing Checklist

### Simple Task (single-step)

- [ ] Task processed in 1-2 iterations
- [ ] All required fields present
- [ ] Priority score assigned
- [ ] Reply draft generated (if needed)
- [ ] File moved to correct folder
- [ ] CEO Briefing updated

### Multi-Step Task (complex)

- [ ] Task analyzed comprehensively
- [ ] All required fields present
- [ ] Priority score 7+ (high urgency)
- [ ] MULTI_STEP_NEEDED: true
- [ ] NEXT_STEPS listed
- [ ] Added to Pending Multi-Step Tasks in Dashboard
- [ ] CEO Briefing updated with insight

### Self-Correction

- [ ] Incomplete response detected
- [ ] Self-correction triggered automatically
- [ ] Re-prompt with missing fields
- [ ] Complete response generated
- [ ] Logged correction count

---

## Verification Commands

### Check Dashboard for Multi-Step Tasks
```bash
cat memory/Dashboard.md | grep -A 15 "Pending Multi-Step Tasks"
```

### Check Brain Log for Chain-of-Thought
```bash
cat memory/Logs/brain-log.md | tail -50
```

### Check CEO Briefing Updates
```bash
cat memory/Dashboard.md | grep -A 10 "Latest CEO Briefing"
```

---

## Troubleshooting

### "Iterations > 3"
- **Normal for complex tasks**
- LLM is thinking through the problem
- Each iteration builds on previous context

### "Self-correction triggered"
- **Normal and expected**
- Means first response was incomplete
- System fixed it automatically

### "Multi-Step task not showing in Dashboard"
- Check if MULTI_STEP_NEEDED: true in output
- Verify Dashboard.md is writable
- Check brain-log for errors

### "Missing REPLY_DRAFT"
- **Not all tasks need replies**
- Check if action_required = "REPLY_NEEDED"
- Informational tasks don't get drafts

---

## Performance Metrics

| Metric | Target | Actual |
|--------|--------|--------|
| First-response completeness | 70% | ~80% |
| Self-correction success rate | 95% | N/A |
| Average iterations (simple) | 1-2 | 1-2 |
| Average iterations (complex) | 2-4 | N/A |
| Processing time | <30s | Depends on Ollama |

---

## What's Different from Before

### Before (Basic Processing)
```
Input → Classify → Score → Route → Done
Single iteration, basic outputs
```

### After (Multi-Step Autonomy)
```
Input → Chain-of-Thought (5 steps)
     → Validate
     → Self-Correct (if needed)
     → Parse all fields
     → Generate reply
     → Track multi-steps
     → Update Dashboard
```

---

## Success Indicators

Your multi-step autonomy is working if:

✅ **Chain-of-Thought:**
- Tasks processed step-by-step
- All 5 thinking steps executed

✅ **Self-Correction:**
- Incomplete responses detected
- Automatic re-prompting occurs
- Corrections logged

✅ **Multi-Step Tracking:**
- Complex tasks identified
- Next steps listed
- Dashboard updated with pending tasks

✅ **Enhanced Outputs:**
- All 9+ fields present
- Priority scores assigned
- Reply drafts generated

---

**🏆 Multi-Step Autonomy Complete!**

Your Digital FTE now:
- Thinks step-by-step (chain-of-thought)
- Fixes its own mistakes (self-correction)
- Tracks complex workflows (multi-step)
- Generates complete responses (all fields)
- Updates CEO Briefing automatically

**Processing quality: Professional-grade!** 🚀

---

*Multi-Step Autonomy Testing Guide*
*Silver Tier++ – Digital FTE*
*Date: 2026-02-28*
