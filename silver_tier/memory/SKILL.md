# Skills – Digital FTE Capabilities

## Skill System Overview

Skills are reusable capabilities that the Digital FTE can apply to tasks. Each skill has:
- **Trigger:** When to use it
- **Input:** What data it needs
- **Action:** What it does
- **Output:** Result format

---

## Skill: Task Classifier

**Purpose:** Classify incoming tasks/emails by urgency and routing destination

### Trigger
- New file detected in `memory/Inbox/`
- File has `.md` extension

### Input
- File path to new item
- File content (Markdown/text)

### Action
1. Read and parse the file content
2. Analyze for urgency keywords: "urgent", "asap", "today", "emergency", "deadline"
3. Determine task type from content
4. Assign priority level: HIGH / MEDIUM / LOW
5. Decide routing: Needs_Action or Done

### Output
```yaml
classification:
  urgency: HIGH|MEDIUM|LOW
  type: task|email|information|request
  routing: Needs_Action|Done
  reasoning: "Explanation of classification"
  suggested_action: "What to do next"
```

### Example Processing

**Input:** `memory/Inbox/new_task.md`
```markdown
Subject: Project deadline tomorrow
Need to finalize the Q1 report by end of day.
This is urgent for the client meeting.
```

**Output:**
```yaml
classification:
  urgency: HIGH
  type: task
  routing: Needs_Action
  reasoning: "Contains 'deadline' and 'urgent' – requires human work"
  suggested_action: "Move to Needs_Action, flag for CEO attention today"
```

---

## Skill: Quick Task Executor

**Purpose:** Automatically complete simple, unambiguous tasks

### Trigger
- Task classified as "Quick Win"
- Task can be completed with known information

### Input
- Task description
- Relevant context/memory

### Action
1. Execute the task (e.g., move file, send reply, update record)
2. Mark as complete
3. Move to `memory/Done/`
4. Log the action

### Output
```yaml
execution:
  status: completed
  action_taken: "Description of what was done"
  result: "Final state"
  timestamp: "2026-02-27T10:30:00"
```

---

## Skill: Email Responder (Draft)

**Purpose:** Draft responses to routine emails

### Trigger
- Email in Inbox requiring response
- Classification: NORMAL priority

### Input
- Email content
- Context from Company_Handbook.md
- Previous similar responses (memory)

### Action
1. Analyze email intent
2. Check Company_Handbook for tone/style guidelines
3. Draft response following protocol
4. Flag for human review

### Output
```yaml
response:
  to: "recipient@example.com"
  subject: "Re: Original Subject"
  body: "Drafted response text..."
  status: draft_pending_review
```

---

## Skill: Weekly Reporter

**Purpose:** Generate Monday Morning CEO Briefing

### Trigger
- Monday detection (or manual trigger)
- Dashboard update needed

### Input
- All tasks from previous week
- Log files from `memory/Logs/`
- Current status of all folders

### Action
1. Scan `memory/Done/` for completed tasks
2. Scan `memory/Needs_Action/` for pending items
3. Review logs for key events
4. Generate structured briefing
5. Update `memory/Dashboard.md`

### Output
- Updated CEO Briefing section in Dashboard.md
- Summary metrics and focus areas

---

## Skill Template

Use this template to add new skills:

```markdown
## Skill: [Skill Name]

**Purpose:** [One-line description]

### Trigger
- [Condition 1]
- [Condition 2]

### Input
- [Required data 1]
- [Required data 2]

### Action
1. [Step 1]
2. [Step 2]
3. [Step 3]

### Output
```yaml
[key]: [value]
```
```

---

## Skill Development Roadmap

### Bronze (Current)
- ✅ Task Classifier
- ✅ Quick Task Executor
- ✅ Weekly Reporter

### Silver (Planned)
- 🔄 Gmail Reader/Classifier
- 🔄 File Organizer (by type, date)
- 🔄 Reminder Scheduler

### Gold (Future)
- ⏳ Social Media Poster
- ⏳ Invoice Processor
- ⏳ Calendar Manager

---

*Skills are the building blocks of Digital FTE autonomy. Each skill makes the system more capable and independent.*
