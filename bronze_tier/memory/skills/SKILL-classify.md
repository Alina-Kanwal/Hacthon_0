# Message Classification Skill

> **Skill Type:** Categorization | **Trigger:** All messages (first skill in chain)

---

## Purpose

Analyze and classify incoming messages into specific categories to determine appropriate processing, routing, and response strategies. This is the first skill applied to all incoming messages.

---

## Classification Categories

### 1. MESSAGE TYPE

| Type | Code | Description | Example |
|------|------|-------------|---------|
| **Email** | EMAIL | Traditional email message | Subject + body format |
| **WhatsApp** | WHATSAPP | WhatsApp chat message | From: +Number, Message: |
| **Task** | TASK | Direct task/request | "Please do X", "Need Y" |
| **Informational** | INFO | FYI, newsletter, update | "FYI", "Update on..." |
| **Question** | QUERY | Seeking information | "How do I...", "What is..." |
| **Meeting** | MEETING | Scheduling/coordination | "Can we meet...", "Schedule..." |
| **Urgent** | URGENT | Time-sensitive critical | "Emergency", "ASAP" |
| **Social** | SOCIAL | Casual, personal | "Lunch?", "How are you?" |

### 2. ACTION REQUIRED

| Action | Description | Response Strategy |
|--------|-------------|-------------------|
| **REPLY_NEEDED** | Requires response | Use SKILL-email-reply |
| **REVIEW_NEEDED** | Needs review/approval | Route to Needs_Action |
| **ACKNOWLEDGE** | Simple acknowledgment needed | Auto-reply or quick note |
| **INFORMATIONAL** | No action required | Archive to Done |
| **DELEGATE** | Should be delegated | Route with delegation note |
| **DISCUSS** | Requires discussion | Flag for meeting |

### 3. DOMAIN AREA

| Domain | Topics | Routing |
|--------|--------|---------|
| **SALES** | Pricing, contracts, leads | Sales team |
| **SUPPORT** | Help requests, issues | Support team |
| **FINANCE** | Invoices, payments, budget | Finance team |
| **HR** | Hiring, policies, leave | HR team |
| **TECHNICAL** | Development, bugs, IT | Tech team |
| **MARKETING** | Campaigns, content | Marketing team |
| **ADMIN** | Operations, logistics | Admin team |
| **GENERAL** | Other, uncategorized | Default routing |

---

## Classification Logic

### Step 1: Detect Message Format

```python
if "From:" and "Message:" lines:
    TYPE = "WhatsApp"
elif "Subject:" and "From:" email headers:
    TYPE = "Email"
elif file starts with "#":
    TYPE = "Task"
else:
    TYPE = "General"
```

### Step 2: Extract Keywords

**Action Keywords:**
- Question: `?`, "how", "what", "when", "where", "why", "who"
- Request: "please", "need", "require", "would like"
- Meeting: "meet", "call", "schedule", "discuss"
- Urgent: "urgent", "asap", "emergency", "deadline"

**Domain Keywords:**
- Sales: "price", "cost", "quote", "buy", "purchase"
- Support: "help", "issue", "problem", "bug", "error"
- Finance: "invoice", "payment", "budget", "cost"
- HR: "hire", "job", "leave", "policy", "team"
- Technical: "code", "develop", "api", "database"

### Step 3: Determine Action Required

```python
if has_question() and needs_answer():
    ACTION = "REPLY_NEEDED"
elif requires_approval():
    ACTION = "REVIEW_NEEDED"
elif is_fyi() or is_newsletter():
    ACTION = "INFORMATIONAL"
elif is_urgent() and needs_immediate_action():
    ACTION = "URGENT"
elif can_delegate():
    ACTION = "DELEGATE"
else:
    ACTION = "ACKNOWLEDGE"
```

---

## Output Format

**Classification result:**
```markdown
# Message Classification

**Message Type:** Email
**Action Required:** REPLY_NEEDED
**Domain:** SALES
**Confidence:** 85%

---

## Analysis Details

### Format Detection
- Has "Subject:" line → ✅ Email format detected
- Has "From:" email address → ✅ Email headers present
- Standard email structure → ✅ Confirmed

### Keyword Analysis
- Question detected: "What is the pricing?"
- Domain keywords: "pricing", "cost", "enterprise plan"
- Action keywords: "interested", "pricing"

### Action Determination
- Contains question → REPLY_NEEDED
- Sales-related → SALES domain
- Pricing inquiry → Needs accurate information

---

## Recommended Skills Chain

1. ✅ SKILL-classify (this skill)
2. → SKILL-priority (score urgency)
3. → SKILL-email-reply (generate draft)
4. → SKILL-routing (determine destination)

---

## Next Steps

Based on classification:
- **Reply Type:** Informational answer required
- **Tone:** Formal (business inquiry)
- **Content Needed:** Pricing information
- **Suggested Routing:** Needs_Action (for sales team review)

---

## Confidence Score

**Factors affecting confidence:**
- Clear format detection (+30%)
- Strong keyword matches (+25%)
- Unambiguous context (+20%)
- Sender relationship (+15%)
- Message clarity (+10%)

**Total:** 85% confidence in this classification
```

---

## Examples

### Example 1: Sales Inquiry

**Input:**
```
Subject: Enterprise Pricing Inquiry
From: potential_client@company.com

Hi, I'm interested in your enterprise plan. What's the pricing for 50 users?
```

**Classification:**
```markdown
**Message Type:** Email
**Action Required:** REPLY_NEEDED
**Domain:** SALES
**Confidence:** 92%

**Reasoning:**
- Clear email format
- Sales keywords: "enterprise", "pricing", "users"
- Question format requires reply
- High confidence due to specific inquiry
```

---

### Example 2: Internal Task

**Input:**
```
# Complete Q1 Report

Please finish the Q1 sales report by Friday.
Include revenue numbers and customer acquisition data.
```

**Classification:**
```markdown
**Message Type:** Task
**Action Required:** REVIEW_NEEDED
**Domain:** GENERAL (Internal)
**Confidence:** 88%

**Reasoning:**
- Task format (# heading)
- Request keywords: "please", "complete"
- Internal task (no external sender)
- Clear deadline and requirements
```

---

### Example 3: WhatsApp Message

**Input:**
```
From: John Smith
Message: Hey, are we still on for the 3 PM meeting?
```

**Classification:**
```markdown
**Message Type:** WhatsApp
**Action Required:** REPLY_NEEDED
**Domain:** GENERAL (Coordination)
**Confidence:** 95%

**Reasoning:**
- WhatsApp format (From: + Message:)
- Meeting coordination
- Simple confirmation needed
- High confidence due to clear format
```

---

### Example 4: Newsletter

**Input:**
```
Subject: Weekly Tech Update #42
From: newsletter@tech.com

Here's what's new in technology this week...
```

**Classification:**
```markdown
**Message Type:** Email
**Action Required:** INFORMATIONAL
**Domain:** MARKETING (but not actionable)
**Confidence:** 90%

**Reasoning:**
- Newsletter format detected
- No action required
- Informational content
- Can be archived
```

---

## Integration Notes

**Skill Chain Position:**
- **First skill** (always runs first)
- **Provides context** for all subsequent skills
- **Determines which skills to activate** next

**Dependencies:**
- Requires message content analysis
- Uses keyword extraction
- Depends on format detection

**Outputs to:**
- SKILL-priority (provides classification context)
- SKILL-email-reply (determines reply type)
- SKILL-routing (influences destination)

---

## Configuration

**Customization options:**
```python
# Domain keywords (add company-specific)
DOMAIN_KEYWORDS = {
    'SALES': ['price', 'quote', 'buy', 'purchase', 'contract'],
    'SUPPORT': ['help', 'issue', 'bug', 'problem', 'error'],
    # Add your domains here
}

# Action threshold adjustments
REPLY_CONFIDENCE_THRESHOLD = 70  # Minimum confidence for auto-reply
```

---

## Testing

**Test Case 1: Ambiguous Message**

**Input:**
```
Subject: Update
From: manager@company.com

Need to discuss the project.
```

**Expected:**
- Type: Email
- Action: DISCUSS
- Domain: GENERAL
- Confidence: Lower (~60%) - ambiguous intent

---

**Test Case 2: Multi-Domain Message**

**Input:**
```
Subject: Technical Support Request - Billing Issue
From: client@company.com

Our API is down and we also have a billing question.
```

**Expected:**
- Type: Email
- Action: URGENT (API down) + REPLY_NEEDED
- Domain: TECHNICAL + FINANCE
- Confidence: High - dual domains detected

---

*Message Classification Skill – Version 1.0*
*Last Updated: 2026-02-28*
