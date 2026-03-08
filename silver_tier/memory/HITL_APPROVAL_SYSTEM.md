# Human-in-the-Loop (HITL) Approval System – Documentation

## Overview

The HITL system prevents Claude from taking dangerous actions without human approval. Instead of executing critical actions directly, Claude creates approval requests in `/Pending_Approval/` and waits for human review.

---

## Folder Structure

```
memory/
├── Pending_Approval/     # Awaiting human review
├── Approved/              # Greenlit actions (ready to execute)
├── Rejected/              # Declined actions (archived)
└── Needs_Action/          # Original Bronze folder (unchanged)
```

---

## File Format & Naming Convention

### Per-Action Folder Structure

Each action requiring approval gets its own folder:

```
Pending_Approval/
└── pending_EMAIL-SEND_20260303_123456_ceo-followup/
    ├── proposed_action.md       # What Claude wants to do
    ├── action_payload.json      # Exact data to send
    └── reasoning.md             # Why Claude thinks this is needed
```

### Naming Convention

**Folder name format:** `pending_{ACTION_TYPE}_{YYYYMMDD}_{HHMMSS}_{slug}/`

**Components:**
- `pending_` – Prefix indicating pending approval
- `{ACTION_TYPE}` – Action category (EMAIL-SEND, LINKEDIN-POST, CALENDAR-CREATE, FILE-DELETE, etc.)
- `{YYYYMMDD}_{HHMMSS}` – Timestamp
- `{slug}` – Short descriptive identifier (e.g., "ceo-followup", "product-launch")

**Examples:**
- `pending_EMAIL-SEND_20260303_123456_ceo-followup/`
- `pending_LINKEDIN-POST_20260303_124000_product-announcement/`
- `pending_CALENDAR-CREATE_20260303_124500_client-meeting/`
- `pending_FILE-DELETE_20260303_125000_old-records/`

---

## File Templates

### 1. proposed_action.md

```markdown
# Proposed Action: Send Email to CEO

**Action Type:** EMAIL-SEND
**Priority:** HIGH
**Risk Level:** MEDIUM
**Proposed by:** Digital FTE (Claude)
**Created:** 2026-03-03T12:34:56

---

## What This Action Does

Sends an email to the CEO with the quarterly sales report attached.

**To:** ceo@company.com
**Subject:** Q1 2026 Sales Report – Ready for Review
**Attachments:** [/reports/q1-2026-sales.pdf]

---

## Why This Needs Human Approval

- **External communication** to C-level executive
- **Contains sensitive business data** (sales figures)
- **Cannot be undone** once sent
- **Affects company reputation** if incorrect

---

## Safety Checks

- [ ] Email address verified
- [ ] Attachment exists and is correct version
- [ ] Subject line is professional
- [ ] Body content reviewed for accuracy
- [ ] No confidential data inappropriately included

---

## Potential Risks

1. **Wrong recipient** – Could send sensitive data to wrong person
2. **Incorrect attachment** – Could send draft instead of final version
3. **Typos** – Professional communication requires accuracy

---

## Alternative Approaches Considered

1. **Send as draft** – Review in email client first (REJECTED: slower workflow)
2. **Request approval via Slack** – Would break automation (REJECTED: not integrated)
3. **Auto-send with notification** – Too risky for CEO communication (SELECTED: HITL)

---

## Execution Plan (If Approved)

1. Load email template from `action_payload.json`
2. Validate all fields
3. Send via MCP email server
4. Log to `memory/Logs/sent-emails.log`
5. Move this folder to `memory/Approved/` with timestamp suffix

---

**Approval Decision:** _[PENDING]_
**Reviewer:** _[YOUR NAME HERE]_
**Review Date:** _[TO BE FILLED]_
**Comments:** _[ADD YOUR FEEDBACK HERE]_
```

### 2. action_payload.json

```json
{
  "action_type": "EMAIL-SEND",
  "action_id": "EMAIL-SEND_20260303_123456_ceo-followup",
  "created": "2026-03-03T12:34:56",
  "created_by": "Digital FTE",
  "payload": {
    "to": "ceo@company.com",
    "cc": ["sales@company.com", "finance@company.com"],
    "bcc": [],
    "subject": "Q1 2026 Sales Report – Ready for Review",
    "body": "Dear CEO,\n\nPlease find attached the Q1 2026 sales report for your review.\n\nKey highlights:\n- Revenue increased by 23% YoY\n- New client acquisitions: 47\n- Customer satisfaction: 94%\n\nPlease review and let me know if you have any questions.\n\nBest regards\nDigital FTE",
    "attachments": [
      {
        "path": "/reports/q1-2026-sales.pdf",
        "content_type": "application/pdf",
        "filename": "q1-2026-sales.pdf"
      }
    ],
    "reply_to": "digital-fte@company.com"
  },
  "execution_parameters": {
    "mcp_server": "email-mcp-server",
    "timeout_seconds": 30,
    "retry_attempts": 3,
    "confirmation_required": true
  }
}
```

### 3. reasoning.md

```markdown
# Reasoning for Proposed Action

## Context

The Q1 sales report has been completed by the finance team and needs to be sent to the CEO for review before the board meeting on Friday.

## Analysis

**Task:** Send Q1 sales report to CEO
**Urgency:** HIGH – Board meeting on Friday
**Complexity:** LOW – Standard email with attachment

**Why Automated:**
- Recurring monthly task
- Standard format each time
- Data already validated by finance team
- CEO prefers proactive delivery

**Why HITL Required:**
- C-level communication
- Contains sensitive financial data
- Attachment must be correct version
- Professional accuracy critical

## Information Sources

1. **Finance team** – Provided final report (validated)
2. **Company handbook** – CEO communication protocol (Section 4.2)
3. **Previous approvals** – CEO prefers direct email over meetings

## Confidence Level

**Overall Confidence:** 85%

**Breakdown:**
- Recipient correct: 100% (verified in company directory)
- Attachment correct: 95% (confirmed with finance team)
- Content appropriate: 90% (follows standard template)
- Timing appropriate: 80% (1 week before meeting is good)

## Alternatives Considered

1. **Schedule meeting** – REJECTED: CEO's calendar full
2. **Send via internal portal** – REJECTED: CEO doesn't check it
3. **Wait for manual trigger** – REJECTED: Defeats automation purpose

## Recommendation

**Proceed with HITL approval.** This is a standard, recurring task with low risk if the attachment is verified. The CEO has previously approved this automation approach.

---

**Generated by:** Digital FTE (Claude Code + Ollama)
**Model:** claude-sonnet-4-6
**Timestamp:** 2026-03-03T12:34:56
```

---

## Approval Workflow

### Step 1: Claude Creates Request

```
Claude determines action needed
    ↓
Action is critical (email, post, delete, etc.)
    ↓
Create folder: Pending_Approval/pending_ACTION-TYPE_TIMESTAMP_slug/
    ↓
Write 3 files: proposed_action.md, action_payload.json, reasoning.md
    ↓
STOP – Do not execute
```

### Step 2: Human Reviews

Human opens the files and reviews:
1. Read `proposed_action.md` – Understand what will happen
2. Check `action_payload.json` – Verify exact data
3. Read `reasoning.md` – Understand why Claude thinks this is needed
4. **Decision:**

**Option A: Approve**
- Move entire folder to `memory/Approved/`
- Optionally add reviewer comments
- Approval Watcher will pick it up

**Option B: Reject**
- Move entire folder to `memory/Rejected/`
- Add rejection reason in comments
- Claude will be notified (future feature)

**Option C: Modify**
- Edit `action_payload.json` with corrections
- Add comments about changes
- Keep in `Pending_Approval/` or move to `Approved/`

### Step 3: Execution (If Approved)

```
Approval Watcher detects folder in Approved/
    ↓
Reads action_payload.json
    ↓
Executes action via MCP server
    ↓
Creates result report
    ↓
Moves folder to Done/ with execution results
```

---

## Action Types Requiring HITL

| Action Type | Risk Level | Examples |
|-------------|------------|----------|
| **EMAIL-SEND** | MEDIUM | Sending emails to external recipients |
| **LINKEDIN-POST** | HIGH | Publishing content to LinkedIn |
| **LINKEDIN-MESSAGE** | HIGH | Sending messages to connections |
| **CALENDAR-CREATE** | LOW | Creating calendar events |
| **CALENDAR-DELETE** | MEDIUM | Canceling events |
| **FILE-DELETE** | MEDIUM | Deleting files (especially in production) |
| **FILE-MODIFY** | LOW-MEDIUM | Editing critical configuration files |
| **PAYMENT-PROCESS** | HIGH | Processing payments or invoices |
| **API-KEY-CREATE** | HIGH | Generating new API keys |
| **DATABASE-CHANGE** | HIGH | Schema modifications, data deletion |
| **DEPLOYMENT** | HIGH | Deploying to production |

---

## Quick Reference

### Create Approval Request (for Claude)

```python
# Pseudocode for Claude
if action_requires_approval(action_type):
    folder = create_approval_folder(action_type, timestamp, slug)

    write_file(folder / "proposed_action.md", generate_action_description())
    write_file(folder / "action_payload.json", generate_action_payload())
    write_file(folder / "reasoning.md", generate_reasoning())

    log(f"Created HITL request: {folder}")
    # STOP – Do not execute
else:
    execute_action(action)
```

### Approve Action (for Human)

```bash
# Option 1: Move to Approved
mv memory/Pending_Approval/pending_EMAIL-SEND_20260303_123456_ceo-followup \
   memory/Approved/

# Option 2: Move to Rejected
mv memory/Pending_Approval/pending_EMAIL-SEND_20260303_123456_ceo-followup \
   memory/Rejected/
```

---

*HITL Approval System – Silver Tier*
*Version 1.0.0*
*Date: 2026-03-03*
