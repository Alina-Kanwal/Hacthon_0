# Skills Index – Digital FTE Agent Skills

> **Silver Tier – Advanced Agent Skills System**
> **Last Updated:** 2026-02-28

---

## Available Skills

### 🎯 Core Skills (Always Active)

| Skill | File | Purpose | Trigger |
|-------|------|---------|---------|
| **Classify** | `SKILL-classify.md` | Message type & category detection | All messages (first) |
| **Priority** | `SKILL-priority.md` | Urgency scoring 1-10 | All messages (after classify) |
| **Email Reply** | `SKILL-email-reply.md` | Generate response drafts | Reply-needed messages |
| **Delegate** | `SKILL-delegate.md` | Determine task delegation | Complex/escalated tasks |

---

## Skill Chain Execution Order

### Standard Processing Chain

```
Incoming Message
       ↓
┌──────────────────────────────────────┐
│ 1. SKILL-classify                    │
│    - Detect message type             │
│    - Identify domain                 │
│    - Determine action required       │
└──────────────┬───────────────────────┘
               ↓
┌──────────────────────────────────────┐
│ 2. SKILL-priority                    │
│    - Score urgency (1-10)            │
│    - Analyze keywords                │
│    - Calculate business impact       │
└──────────────┬───────────────────────┘
               ↓
        [Branch based on action + priority]
               ↓
      ┌────────┴────────┐
      ↓                 ↓
┌──────────┐      ┌──────────────────┐
│ Reply?   │      │ No Reply?        │
│          │      │ or High Value?   │
┌──────────────────┐  │
│ 3. SKILL-email-  │  │
│    reply         │  │
│    - Draft       │  │
│    - Tone        │  │
│    - Content     │  │
└──────┬───────────┘  │
       │              │
       └──────┬───────┘
              ↓
┌──────────────────────────────┐
│ 4. SKILL-delegate (Optional) │
│    - Check delegation needed │
│    - Agent/human/system      │
│    - Escalation criteria     │
└──────────────┬───────────────┘
               ↓
┌──────────────────────────────┐
│ 5. Routing Decision          │
│    - MOVE_TO: Needs_Action   │
│    - MOVE_TO: Done           │
│    - Add classification      │
└──────────────────────────────┘
```

---

## Skill Loading Logic

### Auto-Load Rules

**SKILL-classify:**
- **When:** Always (first skill for all messages)
- **Purpose:** Determine message type and category
- **Output:** Classification context

**SKILL-priority:**
- **When:** Always (after classification)
- **Purpose:** Score urgency 1-10
- **Output:** Priority score

**SKILL-email-reply:**
- **When:** `action_required == "REPLY_NEEDED"`
- **Purpose:** Generate draft response
- **Output:** Reply draft

---

## Skill Metadata

### SKILL-classify

```yaml
name: Message Classification
version: 1.0
type: Categorization
trigger: All messages (default)
priority: 1 (runs first)
inputs:
  - Message content
  - File format
  - Channel source
outputs:
  - message_type (Email/WhatsApp/Task/Info)
  - action_required (REPLY_NEEDED/REVIEW/INFO)
  - domain (SALES/SUPPORT/TECHNICAL/GENERAL)
  - confidence_score (0-100)
```

### SKILL-priority

```yaml
name: Priority Scoring
version: 1.0
type: Analysis
trigger: All messages (after classify)
priority: 2
inputs:
  - Message content
  - Classification context
outputs:
  - priority_score (1-10)
  - urgency_level (CRITICAL/URGENT/HIGH/MEDIUM/LOW)
  - recommended_action
  - routing_suggestion
```

### SKILL-email-reply

```yaml
name: Email Reply Generator
version: 1.0
type: Response Generation
trigger: REPLY_NEEDED action
priority: 3
inputs:
  - Message content
  - Classification context
  - Priority score
outputs:
  - reply_draft
  - tone (Formal/Casual/Urgent)
  - suggested_attachments
  - review_notes
```

### SKILL-delegate

```yaml
name: Task Delegation
version: 1.0
type: Routing Decision
trigger: Complex tasks, high priority, or specialized domains
priority: 4
inputs:
  - Message content
  - Classification context
  - Priority score
  - Domain expertise required
outputs:
  - delegation_decision (Delegate/Handle/Escalate)
  - delegate_to (Agent/Department/System/Human)
  - reason (Why delegation needed)
  - confidence (0-100)
  - estimated_completion_time
```

---

## Skill Configuration

### Enable/Disable Skills

**To disable a skill**, add to front of filename:
- `DISABLED-SKILL-email-reply.md`

**To customize skills**, edit individual skill files.

---

## Adding New Skills

### Skill Template

```markdown
# Skill Name

> **Skill Type:** [Type] | **Trigger:** [When it activates]

---

## Purpose
[What this skill does]

---

## When to Use This Skill
**Auto-triggered when:**
- [Condition 1]
- [Condition 2]

---

## Skill Logic
[Step-by-step logic]

---

## Output Format
[What the skill outputs]

---

## Examples
[2-3 examples]

---

## Integration Notes
[How it fits in skill chain]

---

## Configuration
[Customizable variables]

---

*Skill Name – Version 1.0*
*Last Updated: [Date]*
```

---

## Skill Development Guidelines

### Best Practices

1. **Clear Purpose:** Each skill should do ONE thing well
2. **Input/Output:** Define clear inputs and outputs
3. **Examples:** Provide 2-3 detailed examples
4. **Integration:** Document how it connects to other skills
5. **Testing:** Include test cases

### Skill Types

| Type | Description | Examples |
|------|-------------|----------|
| **Classification** | Categorize messages | classify, domain-detection |
| **Analysis** | Score/analyze content | priority, sentiment |
| **Generation** | Create content | email-reply, summary |
| **Routing** | Determine destination | routing, delegation |
| **Extraction** | Extract info | data-extractor, entity-recognition |

---

## Current Skills Summary

| Skill | Status | Chain Position | Dependencies |
|-------|--------|----------------|--------------|
| SKILL-classify | ✅ Active | 1 (first) | None |
| SKILL-priority | ✅ Active | 2 (after classify) | classify output |
| SKILL-email-reply | ✅ Active | 3 (conditional) | classify + priority |
| SKILL-delegate | ✅ Active | 4 (optional) | classify + priority |

---

## Future Skills (Planned)

- [ ] **SKILL-sentiment.md** – Analyze tone/sentiment
- [ ] **SKILL-summary.md** – Generate message summaries
- [ ] **SKILL-routing.md** – Intelligent routing decisions
- [ ] **SKILL-data-extraction.md** – Extract structured data
- [ ] **SKILL-calendar.md** – Parse and schedule events
- [ ] **SKILL-task-breakdown.md** – Break down complex tasks

---

## Skill Metrics

**Total Skills:** 4 active
**Skills in Development:** 6 planned
**Average Skill Chain Length:** 2-4 skills per message
**Skill Execution Time:** <1 second per skill

---

## Skill Testing

**Test command:**
```bash
# Test a single skill
python brain.py --test-skill SKILL-classify

# Test skill chain
python brain.py --test-chain test_message.md

# Test all skills
python brain.py --test-all-skills
```

---

*Skills Index – Digital FTE Agent Skills*
*Silver Tier – Version 1.0*
*Last Updated: 2026-02-28*
