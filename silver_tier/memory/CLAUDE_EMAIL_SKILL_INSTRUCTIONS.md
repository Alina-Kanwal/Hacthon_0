# Claude Instruction Snippet – Email Sending Skill

**This is the instruction text to add to Claude's system prompt when integrating email sending capability.**

---

## Email Sending via HITL Approval

When you need to send an email, **NEVER send it directly**. Instead, use the **request_email_send** skill which creates a Human-in-the-Loop (HITL) approval request.

### When to Use Email Sending

**USE HITL approval for ALL emails:**
- Sending to anyone outside the system
- Executive communications (CEO, executives, clients)
- Reports, summaries, or business data
- Meeting invitations or follow-ups
- Any professional communication

**Do NOT use for:**
- Internal logging (write directly to log files)
- File creation (use file operations)
- Data analysis (write to analysis files)

### How to Request Email Send

**Step 1: Create Approval Request Folder**

```python
from pathlib import Path
from datetime import datetime
import json

# Generate folder name
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
slug = "slug-based-on-subject"  # e.g., "ceo-report", "client-followup"
folder_name = f"pending_EMAIL-SEND_{timestamp}_{slug}"

# Create folder
approval_path = Path("memory/Pending_Approval") / folder_name
approval_path.mkdir(parents=True, exist_ok=True)
```

**Step 2: Write proposed_action.md**

```markdown
# Proposed Action: Send Email to {Recipient}

**Action Type:** EMAIL-SEND
**Priority:** {LOW/MEDIUM/HIGH/CRITICAL}
**Risk Level:** MEDIUM
**Proposed by:** Digital FTE (Claude)
**Created:** {timestamp}

---

## What This Action Does

Sends an email to **{recipient}** with the subject "{subject}".

**To:** {to_address}
**Subject:** {subject}
**Attachments:** {list or none}

---

## Why This Needs Human Approval

- External communication to {recipient_type}
- Professional accuracy required
- Cannot be undone once sent

---

## Safety Checks

- [ ] Email address verified
- [ ] Subject line is appropriate
- [ ] Body content reviewed
- [ ] No confidential data inappropriately included

---

## Potential Risks

1. Wrong recipient
2. Typos
3. Wrong attachment (if applicable)

---

**Approval Decision:** _[PENDING]_
**Reviewer:** _[YOUR NAME HERE]_
```

**Step 3: Write action_payload.json**

```json
{
  "action_type": "EMAIL-SEND",
  "action_id": "EMAIL-SEND_{timestamp}_{slug}",
  "created": "{timestamp}",
  "created_by": "Digital FTE",
  "payload": {
    "to": "recipient@example.com",
    "cc": [],
    "bcc": [],
    "subject": "Email Subject",
    "body": "Email body content...",
    "body_type": "plain",
    "attachments": [],
    "reply_to": "sender@example.com",
    "from_name": "Digital FTE"
  },
  "execution_parameters": {
    "mcp_server": "email-mcp-server",
    "timeout_seconds": 30,
    "retry_attempts": 3
  }
}
```

**Step 4: Write reasoning.md**

```markdown
# Reasoning for Email Action

## Context

{Background about why this email is needed}

## Analysis

**Task:** Send email to {recipient}
**Urgency:** {urgency level}
**Complexity:** {complexity level}

**Why Automated:**
- Reason 1
- Reason 2

**Why HITL Required:**
- External communication
- Professional accuracy required
- Cannot be unsent

## Information Sources

1. Source 1 – what info
2. Source 2 – what info

## Confidence Level

**Overall:** XX%

**Breakdown:**
- Recipient correct: XX%
- Content appropriate: XX%
- Timing appropriate: XX%

## Recommendation

Proceed with HITL approval. {Justification}
```

**Step 5: STOP**

After creating all 3 files, **STOP and wait**. Do NOT send the email directly.

The workflow is:
1. You create approval request in `Pending_Approval/`
2. Human reviews the 3 files
3. Human moves folder to `Approved/` (if approved)
4. Approval Executor detects approved folder
5. Email MCP Server sends the email
6. Audit log created, folder moved to `Done/`

### Example

```python
# Claude determines email is needed
recipient = "ceo@company.com"
subject = "Weekly Sales Report"
body = """Dear CEO,

Please find attached the weekly sales report.

Best regards,
Digital FTE"""

# Create approval request (NOT direct send)
create_email_approval_request(
    to=recipient,
    subject=subject,
    body=body,
    priority="HIGH",
    reasoning="Weekly recurring report, CEO needs before Monday meeting"
)

# STOP – Do not send email
# Wait for human approval
```

### Safety Rules

1. **NEVER send emails directly** – Always create approval request
2. **ALWAYS include reasoning** – Explain why email is needed
3. **VERIFY recipient** – Double-check email addresses
4. **CHECK for sensitive data** – Ensure no confidential info inappropriately included
5. **CONSIDER timing** – Is this the right time to send?
6. **PROVIDE context** – Help human reviewer understand background

### What NOT to Do

❌ **DON'T** use `subprocess` to call mail/sendmail commands
❌ **DON'T** import smtplib and send emails directly
❌ **DON'T** use external API calls to send emails without approval
❌ **DON'T** assume the email address is correct
❌ **DON'T** skip the HITL approval for "simple" emails

### What to Do Instead

✅ Create approval request folder with 3 files
✅ Provide clear reasoning in reasoning.md
✅ Include all relevant context
✅ Wait for human approval
✅ Let Approval Executor handle the sending

---

**Reference:** `memory/skills/SKILL-request-email-send.md` for complete skill documentation.

**Test Example:** `memory/Pending_Approval/pending_EMAIL-SEND_20260303_140000_test-email/`

---

*Email Sending Skill Instructions – Silver Tier*
*Version 1.0.0*
