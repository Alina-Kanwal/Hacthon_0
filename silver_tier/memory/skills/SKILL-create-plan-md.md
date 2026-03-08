# Agent Skill: Create Plan.md

> **Skill Type:** Planning | **Trigger:** Complex, multi-step tasks detected

---

## Purpose

Create a structured Plan.md file for complex tasks that require multiple steps or coordinated actions.

**Plan.md provides:**
- Clear objective and success criteria
- Step-by-step execution checklist
- Dependencies and sequencing
- Approval requirements
- Progress tracking

---

## When to Create a Plan.md

Create a Plan.md when a task is:

**Complex (multi-step):**
- Requires 3+ distinct actions
- Has dependencies between steps
- Needs coordination across multiple systems
- Takes more than 30 minutes to complete

**Examples:**
- "Create and publish LinkedIn post about Q1 results"
- "Send weekly sales report to 5 executives"
- "Onboard new customer with setup, training, and first project"
- "Launch new product feature announcement across channels"

**Simple tasks DON'T need plans:**
- Send single email
- Post to single channel
- Generate one report
- Quick responses

---

## How to Create a Plan.md

### Step 1: Determine if Plan is Needed

```python
def needs_plan(task):
    """Check if task requires Plan.md"""

    # Complex task indicators
    complexity_markers = [
        'and then', 'after that', 'next step',  # Multiple steps
        'multiple', 'several', 'each',          # Quantity
        'coordinate', 'sequence', 'order'        # Dependencies
    ]

    # Count complexity markers
    complexity_score = sum(
        task.lower().count(marker)
        for marker in complexity_markers
    )

    # Threshold: 3+ markers = needs plan
    return complexity_score >= 3
```

### Step 2: Generate Plan Content

Extract from task:
- **Objective** – What needs to be accomplished
- **Steps** – Break down into sequential actions
- **Dependencies** – What must happen first
- **Approvals** – What requires HITL

### Step 3: Write Plan.md File

```python
from pathlib import Path
from datetime import datetime

# Generate plan ID
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
slug = "slug-based-on-objective"
plan_id = f"PLAN-{timestamp}-{slug}"

# Create plan file
plan_path = Path("memory/Plans") / f"{plan_id}.md"
plan_path.write_text(plan_content)
```

### Step 4: Reference Plan in Reasoning

```python
# In subsequent reasoning, reference the plan
f"Following Plan.md: {plan_id}\nCurrently on Step 1 of 5"
```

---

## Plan.md Format

### YAML Frontmatter

```yaml
---
plan_id: "PLAN-20260303_150000_q1-announcement"
status: "draft"  # draft | pending | approved | in_progress | completed | cancelled
created: "2026-03-03T15:00:00"
created_by: "Digital FTE"
task_complexity: "medium"  # low | medium | high
estimated_steps: 5
requires_approval: true
approval_type: "human"  # null | self | human
depends_on: []
related_watchers: ["filesystem"]
tags: ["linkedin", "sales", "announcement"]
---
```

### Body Structure

```markdown
# Objective

{Clear, concise description of what this plan aims to accomplish}

## Context & Background

{Why this plan is needed, what triggered it}

## Success Criteria

- [ ] {Criterion 1}
- [ ] {Criterion 2}
- [ ] {Criterion 3}

## Steps

### Step 1: {Title}
**Status:** ⏳ Pending

**Description:**
{What this step accomplishes}

**Actions:**
- [ ] {Sub-action 1}
- [ ] {Sub-action 2}

**Expected Output:**
{What this step produces}

**Dependencies:**
{What must be completed first}

### Step 2: {Title}
**Status:** ⏳ Pending

{...}

## Approval Required

**Requires Approval:** Yes

**Approver:** Human
**Approval Criteria:**
- [ ] Content approved
- [ ] Timing approved
- [ ] Channels approved

## Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| {Risk 1} | Medium | High | {Mitigation} |

## Timeline

| Step | Estimate | Actual | Notes |
|------|----------|--------|-------|
| Step 1 | 30 min | | |
| Step 2 | 1 hour | | |

## Execution Notes

{Notes added during execution}

## Completion Report

{Summary when complete}
```

---

## Example: Complete Plan.md

```markdown
---
plan_id: "PLAN-20260303_150000_q1-linkedin-announcement"
status: "draft"
created: "2026-03-03T15:00:00"
created_by: "Digital FTE"
task_complexity: "medium"
estimated_steps: 5
requires_approval: true
approval_type: "human"
depends_on: []
related_watchers: ["filesystem"]
tags: ["linkedin", "sales", "announcement"]
---

# Objective

Create and publish a LinkedIn post announcing Q1 2026 sales results to generate leads and engage with prospects.

## Context & Background

Q1 sales report completed showing 23% YoY growth. Sales team wants to leverage this on LinkedIn to:
- Attract enterprise prospects
- Demonstrate market traction
- Generate inbound leads
- Build brand awareness

**Trigger:** Watcher detected file "post q1 results to linkedin.md" in Inbox

## Success Criteria

This plan will be successful when:
- [ ] LinkedIn post is published with correct content
- [ ] Post includes chart/graph from sales report
- [ ] Post is approved before publishing (HITL)
- [ ] Post generates at least 10 engagement actions (likes, comments)
- [ ] Leads tracked from post engagement

## Steps

### Step 1: Extract Key Metrics from Sales Report
**Status:** ⏳ Pending

**Description:**
Read Q1 sales report and extract key metrics for LinkedIn post.

**Actions:**
- [ ] Read sales report PDF
- [ ] Extract revenue growth (23% YoY)
- [ ] Extract customer acquisition numbers (47 enterprises)
- [ ] Extract customer satisfaction score (94%)
- [ ] Note regional growth leader (APAC 45%)

**Expected Output:**
Markdown-formatted key points for LinkedIn post:
```markdown
Q1 2026 Highlights:
- Revenue: $2.4M (↑23% YoY)
- New customers: 47 enterprises
- Satisfaction: 94%
- Regional leader: APAC (↑45%)
```

**Dependencies:**
- Sales report PDF must exist at `/reports/sales/q1-2026.pdf`

---

### Step 2: Create Chart Image
**Status:** ⏳ Pending

**Description:**
Create visual chart from sales data for LinkedIn post image.

**Actions:**
- [ ] Extract chart from PDF or create new chart
- [ ] Save as PNG file
- [ ] Verify image quality and readability
- [ ] Save to `/images/q1-2026-chart.png`

**Expected Output:**
Chart image file at `/images/q1-2026-chart.png`

**Dependencies:**
- Step 1 complete (metrics extracted)

---

### Step 3: Draft LinkedIn Post Content
**Status:** ⏳ Pending

**Description:**
Write compelling LinkedIn post content using extracted metrics.

**Actions:**
- [ ] Write hook (attention-grabbing opening)
- [ ] Write body (key metrics in bullet points)
- [ ] Add value proposition (why this matters)
- [ ] Include call-to-action (contact us for demo)
- [ ] Add hashtags (3-5 relevant tags)
- [ ] Proofread for tone and clarity

**Expected Output:**
LinkedIn post content:
```
Excited to announce our Q1 2026 results! 🚀

We've achieved:

💰 $2.4M revenue (↑23% YoY)
🤝 47 new enterprise customers
⭐ 94% customer satisfaction
🌏 APAC leading with 45% growth

This growth is a testament to our amazing team and loyal customers.

Want to see how we did it? DM me for a demo! #Sales #Growth #B2B
```

**Dependencies:**
- Step 1 complete (metrics available)

---

### Step 4: Create HITL Approval Request
**Status:** ⏳ Pending

**Description:**
Create approval request folder in Pending_Approval/ for LinkedIn post.

**Actions:**
- [ ] Create folder: `pending_LINKEDIN-POST_{timestamp}_q1-announcement/`
- [ ] Write `proposed_action.md` (what will be posted, risks, safety checks)
- [ ] Write `action_payload.json` (post text, image path, hashtags)
- [ ] Write `reasoning.md` (why this post is valuable)
- [ ] STOP – Wait for human approval

**Expected Output:**
Approval request folder with 3 files in `memory/Pending_Approval/`

**Dependencies:**
- Step 2 complete (image ready)
- Step 3 complete (content drafted)

---

### Step 5: Execute Post (After Approval)
**Status:** ⏳ Pending

**Description:**
After human approval, post to LinkedIn via MCP server.

**Actions:**
- [ ] Monitor `memory/Approved/` folder
- [ ] Detect approval of `pending_LINKEDIN-POST_...`
- [ ] Approval Executor posts via LinkedIn MCP Server
- [ ] Capture LinkedIn post URL
- [ ] Log to audit log
- [ ] Move approval folder to Done/

**Expected Output:**
- LinkedIn post published with URL
- Audit log entry created
- Approval folder in Done/ with results

**Dependencies:**
- Step 4 complete (approval folder created)
- Human approval (folder moved to Approved/)
- Approval Executor running

---

## Approval Required

**Requires Approval:** Yes

**Approver:** Human
**Approval Type:** HITL (Human-in-the-Loop)

**Approval Criteria:**
- [ ] Content is professional and appropriate
- [ ] No confidential or sensitive information
- [ ] Aligns with company brand and voice
- [ ] Complies with LinkedIn guidelines
- [ ] Image is clear and professional
- [ ] Hashtags are relevant

**Rationale:**
LinkedIn posts are public-facing, cannot be easily undone, and represent the company brand professionally.

---

## Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Inappropriate content | Low | High | HITL approval before posting |
| LinkedIn ToS violation | Medium | High | HITL approval + review guidelines |
| Low engagement | Medium | Low | Track metrics, optimize future posts |
| Technical issues | Low | Medium | Playwright/browser fallback |
| Wrong image attached | Low | Medium | HITL review verifies attachments |

---

## Timeline

| Step | Estimate | Actual | Notes |
|------|----------|--------|-------|
| Step 1: Extract metrics | 15 min | | Read PDF, extract data |
| Step 2: Create chart | 30 min | | Create/save image |
| Step 3: Draft content | 20 min | | Write LinkedIn post |
| Step 4: HITL request | 10 min | | Create approval folder |
| Step 5: Execute post | 5 min | | After approval |
| **Total** | **80 min** | | ~1.3 hours |

---

## Related Resources

- **Documents:** `/reports/sales/q1-2026.pdf`
- **Images:** `/images/q1-2026-chart.png` (to be created)
- **References:** LinkedIn best practices guide
- **Data Sources:** Q1 sales report from Finance team

---

## Execution Notes

**2026-03-03 15:30:** Plan created. Starting Step 1.

---

## Completion Report

*To be filled when plan is completed.*

**Completed:** {timestamp}
**Duration:** {actual time taken}
**Final Status:** ✅ Success | ❌ Failed | ⚠️ Partial

**Summary:**
{What was accomplished}

**LinkedIn Post URL:**
{URL of published post}

**Engagement Results:**
- Likes: {count}
- Comments: {count}
- Shares: {count}
- Leads generated: {count}

**Issues Encountered:**
{Any problems and how they were resolved}

**Next Steps:**
- Monitor post engagement
- Respond to comments
- Track lead conversions
- Plan next quarterly announcement

---

*Plan: Q1 LinkedIn Announcement*
*Created: 2026-03-03T15:00:00*
*Created by: Digital FTE*
*Status: draft*
```

---

## Plan Status Workflow

```
draft → pending → approved → in_progress → completed
        ↓                           ↓
     cancelled ←───────────────────┘
```

### Status Definitions

- **draft:** Plan initially created
- **pending:** Awaiting approval
- **approved:** Ready to execute
- **in_progress:** Currently executing
- **completed:** Successfully finished
- **cancelled:** Cancelled before execution

---

## Integration with Other Skills

**Used Before:**
- SKILL-classify – Identifies task complexity
- SKILL-priority – Scores task urgency
- SKILL-create-plan-md – Creates this plan

**Used With:**
- SKILL-request-linkedin-post – If plan includes LinkedIn post
- SKILL-request-email-send – If plan includes email

**Triggers:**
- Task has 3+ complexity markers
- Task mentions multiple steps
- Task includes "and then", "after that", "next step"

---

## Quick Reference

### When to Create Plan

```
IF (task mentions multiple steps)
   OR (task has 3+ complexity markers)
   OR (task estimated >30 minutes):
   CREATE_PLAN()
```

### Plan File Location

```
memory/Plans/PLAN-YYYYMMDD_HHMMSS_slug.md
```

### Updating Plan Status

```python
# To update plan status
def update_plan_status(plan_id, new_status):
    plan_path = Path(f"memory/Plans/{plan_id}.md")
    content = plan_path.read_text()

    # Update status in YAML frontmatter
    content = re.sub(
        r'status: ".*"',
        f'status: "{new_status}"',
        content
    )

    plan_path.write_text(content)
```

---

## Success Criteria

The plan is successful when:
- ✅ All steps completed successfully
- ✅ Success criteria met
- ✅ No critical issues encountered
- ✅ Documented in completion report
- ✅ Learnings captured for future plans

---

*Agent Skill: Create Plan.md – Version 1.0.0*
*Last Updated: 2026-03-03*
