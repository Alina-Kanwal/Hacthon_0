# Priority Scoring Skill

> **Skill Type:** Analysis & Scoring | **Trigger:** All messages (default skill)

---

## Purpose

Analyze incoming messages and assign a priority score (1-10) based on urgency, importance, deadlines, and sender relationship. This score helps determine processing order and routing decisions.

---

## Scoring System

### Priority Scale

| Score | Level | Description | Action Required |
|-------|-------|-------------|-----------------|
| **10** | 🚨 CRITICAL | System down, emergency, immediate threat | Process NOW |
| **9** | 🔴 URGENT | Today's deadline, executive request | Process within 1 hour |
| **8** | 🔴 HIGH | This week deadline, important client | Process today |
| **7** | 🟠 MEDIUM-HIGH | Follow-up needed, meeting prep | Process within 24 hours |
| **6** | 🟡 MEDIUM | Standard task, normal business | Process within 48 hours |
| **5** | 🟢 NORMAL | Routine request, informational | Process within 3-5 days |
| **4** | 🟢 LOW-NORMAL | FYI, optional task | Process when convenient |
| **3** | 🔵 LOW | Nice to have, can defer | Process within 1-2 weeks |
| **2** | 🟣 VERY LOW | Backlog, optional | Process when backlog clear |
| **1** | ⚪ ARCHIVE | Informational only, no action | Archive only |

---

## Scoring Criteria

### 1. Urgency Keywords (Base Score)

| Keywords | Score Impact |
|----------|--------------|
| emergency, critical, urgent, asap, immediately | +5 |
| today, end of day, now | +4 |
| tomorrow, deadline | +3 |
| this week, by Friday | +2 |
| next week, upcoming | +1 |

### 2. Sender Importance

| Sender Type | Score Impact |
|-------------|--------------|
| CEO, Executive, Board | +3 |
| Important Client, VIP | +2 |
| Manager, Team Lead | +1 |
| Colleague, Peer | 0 |
| Unknown sender | -1 |

### 3. Business Impact

| Impact Type | Score Impact |
|-------------|--------------|
| Revenue affecting ($$$) | +4 |
| Client relationship | +3 |
| Project blocking | +2 |
| Team coordination | +1 |
| Informational | 0 |

### 4. Time Sensitivity

| Time Factor | Score Impact |
|-------------|--------------|
| Past due | +5 |
| Due today | +4 |
| Due tomorrow | +3 |
| Due this week | +2 |
| Due next week | +1 |
| No deadline | 0 |

---

## Scoring Algorithm

```
BASE_SCORE = 5

FINAL_SCORE = BASE_SCORE
            + urgency_keywords_score
            + sender_importance_score
            + business_impact_score
            + time_sensitivity_score

# Clamp to range 1-10
FINAL_SCORE = max(1, min(10, FINAL_SCORE))
```

---

## Examples

### Example 1: Urgent Client Email

**Input:**
```
From: ceo@importantclient.com
Subject: URGENT: Contract renewal

Our contract expires tomorrow. Need immediate confirmation or we'll lose the deal.
```

**Scoring:**
```
BASE_SCORE = 5
+ Urgency ("URGENT", "tomorrow") = +4
+ Sender (CEO, important client) = +3
+ Business Impact (contract, revenue) = +4
───────────────────────────────────────
FINAL_SCORE = 16 → clamped to 10
```

**Result:** Priority **10** (CRITICAL)

---

### Example 2: Team Meeting Request

**Input:**
```
From: john@company.com
Subject: Team sync

Can we schedule a quick sync next week to discuss the project roadmap?
```

**Scoring:**
```
BASE_SCORE = 5
+ Urgency ("next week") = +1
+ Sender (colleague) = 0
+ Business Impact (team coordination) = +1
+ Time Sensitivity (next week) = +1
───────────────────────────────────────
FINAL_SCORE = 8
```

**Result:** Priority **8** (HIGH)

---

### Example 3: Newsletter

**Input:**
```
From: newsletters@tech.com
Subject: Weekly Tech Update

Here's what's new in technology this week...
```

**Scoring:**
```
BASE_SCORE = 5
+ Urgency (none) = 0
+ Sender (unknown) = -1
+ Business Impact (informational) = 0
+ Time Sensitivity (none) = 0
───────────────────────────────────────
FINAL_SCORE = 4
```

**Result:** Priority **4** (LOW-NORMAL)

---

## Output Format

**Skill output includes:**
```markdown
# Priority Analysis

**Priority Score:** 8/10
**Level:** HIGH
**Recommended Action:** Process within 24 hours

---

## Scoring Breakdown

| Factor | Impact | Score |
|--------|--------|-------|
| Base Score | — | 5 |
| Urgency Keywords | "deadline", "Friday" | +2 |
| Sender Importance | Manager | +1 |
| Business Impact | Project deliverable | +2 |
| Time Sensitivity | This week | +2 |

---

## Reasoning

This message scores HIGH because:
- Contains deadline references ("Friday")
- From a manager (sender importance)
- Relates to project deliverables (business impact)
- Time-sensitive (this week)

---

## Recommendation

**Route To:** Needs_Action
**Follow-up Required:** Yes
**Suggested Response:** Generate draft reply

---

## Next Steps

1. Review and prioritize above other tasks
2. Consider delegating if workload permits
3. Set reminder for deadline check-in
```

---

## Integration Notes

**Used in skill chain:**
- **Position:** First skill (default for all messages)
- **Output:** Priority score used by routing decisions
- **Affects:** SKILL-email-reply (urgency affects tone)
- **Affects:** SKILL-routing (score determines destination)

---

## Special Cases

### Escalation Rules

**Auto-escalate to Priority 10 if:**
- Multiple urgency keywords detected
- Executive sender + urgent keywords
- Revenue impact > $10,000 mentioned
- Legal/compliance keywords detected

**Auto-downgrade to Priority 1 if:**
- Marketing/promotional content detected
- Newsletter/mailing list patterns
- Automated system notifications

---

## Configuration

**Customizable thresholds:**
```python
# Priority thresholds for routing
URGENT_THRESHOLD = 8      # Route to Needs_Action immediately
HIGH_THRESHOLD = 6        # Process same day
MEDIUM_THRESHOLD = 4      # Process within 48 hours
LOW_THRESHOLD = 2         # Process when convenient
```

---

## Testing Examples

### Test Case 1: Mixed Signals

**Input:**
```
From: friend@company.com
Subject: URGENT!!! Lunch?

Hey, urgent question - where are we going for lunch? 😄
```

**Expected Score:** 2-3
**Reasoning:** Despite "urgent" keyword, context is casual/social

---

### Test Case 2: Hidden Urgency

**Input:**
```
From: client@company.com
Subject: Question about invoice

Just checking on invoice #12345 - our accounting system shows it overdue.
```

**Expected Score:** 7-8
**Reasoning:** Payment issue (business impact) + overdue (time sensitivity)

---

*Priority Scoring Skill – Version 1.0*
*Last Updated: 2026-02-28*
