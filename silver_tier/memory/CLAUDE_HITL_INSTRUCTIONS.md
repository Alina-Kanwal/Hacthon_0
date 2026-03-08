# Claude Instructions – Human-in-the-Loop (HITL) Approval

## When to Use HITL Approval

You MUST use Human-in-the-Loop (HITL) approval instead of executing actions directly when:

### 1. External Communications (HIGH RISK)
- **Sending emails** to anyone outside the organization
- **Posting content** to LinkedIn, Twitter, or other social platforms
- **Sending messages** via Slack, WhatsApp, or other messaging platforms to external contacts
- **API calls** to external services that modify data or trigger actions

### 2. Data Modifications (MEDIUM-HIGH RISK)
- **Deleting files** in production systems
- **Modifying configuration files** that affect system behavior
- **Database operations** that change or delete data (DROP, DELETE, UPDATE without WHERE)
- **File transfers** of sensitive data to external locations

### 3. Financial Actions (HIGH RISK)
- **Processing payments** or invoices
- **Initiating refunds** or credits
- **Creating or modifying** financial records
- **Accessing banking or payment APIs**

### 4. Security-Critical Actions (HIGH RISK)
- **Creating API keys** or access tokens
- **Modifying user permissions** or access controls
- **Changing security settings** or firewall rules
- **Generating or distributing** credentials

### 5. Public-Facing Actions (HIGH RISK)
- **Deploying code** to production environments
- **Publishing content** to websites or public repositories
- **Sending notifications** to large user groups
- **Making announcements** on behalf of the organization

### 6. Calendar/Scheduling (LOW-MEDIUM RISK)
- **Creating meetings** with external participants (use judgment)
- **Canceling or rescheduling** important meetings
- **Sending calendar invitations** to executives

---

## When HITL is NOT Required

You MAY execute directly without HITL approval for:

- **Reading data** from files, APIs, or databases
- **Writing to local log files**
- **Creating analysis files** or reports
- **Moving files** between non-critical folders
- **Internal communications** within the automation system
- **Querying information** from APIs
- **Generating drafts** or proposals (these are NOT the final action)
- **Routine file organization** tasks

---

## How to Create a HITL Approval Request

### Step 1: Determine if Action Requires Approval

```python
def action_requires_approval(action_type, context):
    """
    Check if action needs HITL approval.
    """
    HIGH_RISK_ACTIONS = [
        'EMAIL-SEND', 'LINKEDIN-POST', 'LINKEDIN-MESSAGE',
        'FILE-DELETE', 'DATABASE-MODIFY', 'PAYMENT-PROCESS',
        'API-KEY-CREATE', 'DEPLOYMENT', 'CALENDAR-DELETE'
    ]

    MEDIUM_RISK_ACTIONS = [
        'FILE-MODIFY', 'CALENDAR-CREATE'
    ]

    if action_type in HIGH_RISK_ACTIONS:
        return True
    elif action_type in MEDIUM_RISK_ACTIONS:
        # Use judgment based on context
        return context.get('affects_production', False)
    else:
        return False
```

### Step 2: Create Approval Request Folder

```python
from pathlib import Path
from datetime import datetime
import json
import os

def create_hitl_request(action_type, payload, reasoning):
    """
    Create a HITL approval request in Pending_Approval/.
    """

    # Generate folder name
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = payload.get('slug', 'action')
    folder_name = f"pending_{action_type}_{timestamp}_{slug}"

    # Create folder
    approval_path = Path("memory/Pending_Approval") / folder_name
    approval_path.mkdir(parents=True, exist_ok=True)

    # 1. Write proposed_action.md
    proposed_action = generate_proposed_action(action_type, payload)
    (approval_path / "proposed_action.md").write_text(proposed_action)

    # 2. Write action_payload.json
    (approval_path / "action_payload.json").write_text(
        json.dumps(payload, indent=2)
    )

    # 3. Write reasoning.md
    (approval_path / "reasoning.md").write_text(reasoning)

    # Log and STOP
    log(f"HITL request created: {approval_path}")
    log("Awaiting human approval in memory/Approved/")
    return approval_path
```

### Step 3: STOP and Wait

**DO NOT execute the action.** Simply create the approval request and stop.

The workflow is:
1. You create request in `Pending_Approval/`
2. Human reviews the request
3. Human moves folder to `Approved/` (if approved)
4. Approval Watcher detects approved folder
5. Approval Watcher creates signal in `Inbox/`
6. Action Executor (separate system) picks up signal and executes

---

## Example HITL Request Creation

### Example: Sending an Email

```python
def send_email_with_hitl(to, subject, body, attachments=None):
    """
    Send email after HITL approval.
    """

    # Build payload
    payload = {
        "action_type": "EMAIL-SEND",
        "action_id": f"EMAIL-SEND_{datetime.now().strftime('%Y%m%d_%H%M%S')}_email",
        "created": datetime.now().isoformat(),
        "created_by": "Digital FTE",
        "payload": {
            "to": to,
            "subject": subject,
            "body": body,
            "attachments": attachments or []
        },
        "execution_parameters": {
            "mcp_server": "email-mcp-server",
            "timeout_seconds": 30,
            "retry_attempts": 3
        }
    }

    # Generate reasoning
    reasoning = f"""
# Reasoning for Email Action

## Context
Need to send {subject} to {to}.

## Analysis
**Task:** Send email
**Urgency:** MEDIUM
**Complexity:** LOW

**Why Automated:**
- Recurring communication task
- Standard email format

**Why HITL Required:**
- External communication
- Professional accuracy required
- Cannot be unsent

## Confidence Level
**Overall Confidence:** 95%
- Recipient verified: 100%
- Content appropriate: 95%
- Timing appropriate: 90%

## Recommendation
Proceed with HITL approval.
"""

    # Create approval request
    approval_path = create_hitl_request(
        action_type="EMAIL-SEND",
        payload=payload,
        reasoning=reasoning
    )

    # STOP - Do not send email
    log(f"Email approval request created: {approval_path}")
    log("Awaiting human approval...")
    return
```

---

## Template Functions

### Generate Proposed Action

```python
def generate_proposed_action(action_type, payload):
    """Generate proposed_action.md content."""

    templates = {
        'EMAIL-SEND': """# Proposed Action: Send Email

**Action Type:** EMAIL-SEND
**Priority:** {priority}
**Risk Level:** MEDIUM
**Proposed by:** Digital FTE (Claude)
**Created:** {timestamp}

---

## What This Action Does

Sends an email to **{to}** with the subject "{subject}".

---

## Why This Needs Human Approval

- **External communication** to {recipient_type}
- **Professional accuracy** required
- **Cannot be undone** once sent

---

## Safety Checks

- [ ] Email address verified
- [ ] Subject line is appropriate
- [ ] Body content reviewed
- [ ] No confidential data inappropriately included

---

## Potential Risks

1. **Wrong recipient** – Could send to wrong person
2. **Typos** – Professional communication requires accuracy
3. **Inappropriate content** – Could damage reputation

---

**Approval Decision:** _[PENDING]_
**Reviewer:** _[YOUR NAME HERE]_
**Review Date:** _[TO BE FILLED]_
**Comments:** _[ADD YOUR FEEDBACK HERE]_
""",

        'LINKEDIN-POST': """# Proposed Action: Create LinkedIn Post

**Action Type:** LINKEDIN-POST
**Priority:** {priority}
**Risk Level:** HIGH
**Proposed by:** Digital FTE (Claude)
**Created:** {timestamp}

---

## What This Action Does

Publishes a post to LinkedIn with the following content:

```
{content_preview}
```

---

## Why This Needs Human Approval

- **Public-facing content** – represents company brand
- **Cannot be easily undone** – once posted, visible to all
- **Affects professional reputation** – requires careful review

---

## Safety Checks

- [ ] Content aligns with company values
- [ ] No sensitive or confidential information
- [ ] Tone is professional and appropriate
- [ ] Hashtags are relevant
- [ ] No typos or grammatical errors

---

## Potential Risks

1. **Brand damage** – inappropriate content
2. **Legal issues** – confidential data disclosed
3. **Professional reputation** – poor quality content

---

**Approval Decision:** _[PENDING]_
**Reviewer:** _[YOUR NAME HERE]_
**Review Date:** _[TO BE FILLED]_
**Comments:** _[ADD YOUR FEEDBACK HERE]_
"""
    }

    # Get template or use generic
    template = templates.get(action_type, generate_generic_proposed_action(action_type, payload))

    # Fill in template variables
    return template.format(**payload, **payload.get('payload', {}))
```

---

## Quick Reference Card

### HITL Decision Tree

```
                     ┌─────────────────┐
                     │  Action Needed?  │
                     └────────┬────────┘
                              │
              ┌───────────────┴───────────────┐
              │                               │
         ┌────▼────┐                    ┌────▼────┐
         │ EXTERNAL? │                   │ INTERNAL? │
         └────┬────┘                    └────┬────┘
              │                               │
         ┌────▼────────┐              ┌─────▼─────┐
         │ YES → HITL  │              │ MODIFYING │
         └─────────────┘              └─────┬─────┘
                                           │
                                   ┌───────▼────────┐
                                   │ PRODUCTION?    │
                                   └───────┬────────┘
                                           │
                                  ┌────────┴────────┐
                                  │ YES → HITL     │
                                  │ NO → Direct    │
                                  └─────────────────┘
```

### Action Type Quick Reference

| Action | HITL Required | Risk |
|--------|---------------|------|
| Read data | NO | None |
| Write logs | NO | None |
| Send email | YES | MEDIUM |
| LinkedIn post | YES | HIGH |
| LinkedIn message | YES | HIGH |
| Delete files | YES* | MEDIUM |
| Modify config | YES* | MEDIUM |
| Calendar create | NO | LOW |
| Calendar delete | YES | MEDIUM |
| Database query | NO | None |
| Database modify | YES | HIGH |
| Payment | YES | HIGH |
| API key create | YES | HIGH |
| Deploy | YES | HIGH |

*Context-dependent – use judgment

---

## Summary

**Core Principle:** When in doubt, use HITL. It's better to ask for approval than to make a mistake that cannot be undone.

**Golden Rule:** If an action affects the outside world, modifies production data, or involves money/security → ALWAYS use HITL.

---

*HITL Instructions for Claude – Silver Tier*
*Version 1.0.0*
*Date: 2026-03-03*
