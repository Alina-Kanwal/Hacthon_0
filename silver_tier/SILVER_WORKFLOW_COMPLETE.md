# 🚀 SILVER TIER – END-TO-END WORKFLOW

## COMPLETE AUTONOMOUS WORKFLOW

```
┌─────────────────────────────────────────────────────────────────────────┐
│                   DIGITAL FTE – AUTONOMOUS WORKFLOW                   │
│              Watcher → Plan → HITL → Execute → Log → Done                │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ PHASE 1: INPUT – Watcher Detection                                     │
└─────────────────────────────────────────────────────────────────────────┘

User creates task file:
  "Post q1 results to linkedin.md"
         ↓
  memory/Inbox/post-q1-results-to-linkedin.md
         ↓
  watcher.py detects (on_created event)
         ↓
  Calls: simple_brain.py


┌─────────────────────────────────────────────────────────────────────────┐
│ PHASE 2: Processing – Skill Chain Execution                           │
└─────────────────────────────────────────────────────────────────────────┘

simple_brain.py executes skill chain:
         ↓
  SKILL-classify
    ├─ Type: Task
    ├─ Action: MULTI_STEP_TASK
    └─ Domain: MARKETING
         ↓
  SKILL-priority
    ├─ Score: 8/10 (HIGH)
    └─ Urgency: MEDIUM
         ↓
  SKILL-create-plan-md ←─────────────┐
    (Complexity detected: 5 steps)   │
                                    │
         ↓                          │
  Creates: memory/Plans/           │
    PLAN-20260303_150000_          │
    q1-linkedin-announcement.md    │
                                    │
         ↓                          │
  References plan in reasoning    │
                                    │
         ↓                          │
  SKILL-request-linkedin-post ────┘
    (From plan Step 4)
         ↓
  Creates: memory/Pending_Approval/
    pending_LINKEDIN-POST_
    20260303_160000_q1-results/
         ├─ proposed_action.md
         ├─ action_payload.json
         └─ reasoning.md
         ↓
  STOPS – Claude waits for approval


┌─────────────────────────────────────────────────────────────────────────┐
│ PHASE 3: Human Review – HITL Approval                                │
└─────────────────────────────────────────────────────────────────────────┘

Human reviews approval request:
         ↓
  Reads all 3 files in
  pending_LINKEDIN-POST_.../
         ↓
  Decides: APPROVE
         ↓
  Moves folder to:
  memory/Approved/
    pending_LINKEDIN-POST_
    20260303_160000_q1-results/


┌─────────────────────────────────────────────────────────────────────────┐
│ PHASE 4: Execution – Approval Executor                                │
└─────────────────────────────────────────────────────────────────────────┘

Terminal 1: run-approval-executor.bat
         ↓
  Polls memory/Approved/ (every 30s)
         ↓
  Detects new folder:
  pending_LINKEDIN-POST_...
         ↓
  Reads: action_payload.json
         ↓
  Extracts payload:
  {
    "post_text": "Excited to announce...",
    "image_path": "/images/...",
    "hashtags": ["#Sales", "#Growth"]
  }
         ↓
  Calls: LinkedInMCPServer.post_to_linkedin(payload)
         ↓
  LinkedInMCPServer (Playwright):
    ├─ Launch browser (Chromium, headless)
    ├─ Navigate to linkedin.com
    ├─ Login (LINKEDIN_EMAIL + LINKEDIN_PASSWORD)
    ├─ Go to feed
    ├─ Click "Start a post"
    ├─ Type post text
    ├─ Attach image
    ├─ Click "Post"
    └─ Return post URL
         ↓
  Result: {
    "success": true,
    "post_id": "LINKEDIN-POST-1234567890",
    "url": "https://www.linkedin.com/feed/update/..."
  }


┌─────────────────────────────────────────────────────────────────────────┐
│ PHASE 5: Audit & Cleanup                                               │
└─────────────────────────────────────────────────────────────────────────┘

AuditLogger:
         ↓
  Logs to: memory/Logs/2026-03-03.jsonl
  {
    "timestamp": "2026-03-03T16:05:00",
    "status": "SUCCESS",
    "action_type": "LINKEDIN-POST",
    "action_id": "LINKEDIN-POST-20260303_160000_q1-results",
    "duration_seconds": 45.2,
    "details": {
      "post_url": "https://www.linkedin.com/feed/update/..."
    }
  }
         ↓
Approval Executor:
         ↓
  Write: execution_result.json
  (in approval folder)
         ↓
  Move folder to:
  memory/Done/
    20260303_160500_
    pending_LINKEDIN-POST_
    20260303_160000_q1-results/


✅ COMPLETE: LinkedIn post live + logged + archived


════════════════════════════════════════════════════════════════════════════════


KEY INTEGRATION POINTS:

┌─────────────────────┐
│     WATCHERS         │
│                     │
│  ┌───────────────┐  │
│  │ Gmail         │  │ → Emails → Inbox
│  │ Filesystem    │  │ → Tasks → Inbox
│  │ Approval      │  │ → Signals → Inbox
│  │ [Future...]   │  │
│  └───────────────┘  │
└─────────────────────┘
         ↓
    memory/Inbox/
         ↓
┌─────────────────────┐
│  BRONZE PROCESSING  │
│                     │
│  ┌───────────────┐  │
│  │ simple_brain  │  │
│  │ or brain.py   │  │
│  └───────────────┘  │
└─────────────────────┘
         ↓
┌─────────────────────┐
│   AGENT SKILLS      │
│                     │
│  ┌───────────────┐  │
│  │ classify      │  │
│  │ priority      │  │
│  │ create-plan   │  │ ← NEW
│  │ request-email │  │
│  │ request-linkedin│ │ ← NEW
│  │ [future...]   │  │
│  └───────────────┘  │
└─────────────────────┘
         ↓
   memory/Pending_Approval/
         ↓
┌─────────────────────┐
│   HUMAN APPROVAL    │
│                     │
│  Review → Approve  │
│        ↓           │
│   memory/Approved/  │
└─────────────────────┘
         ↓
┌─────────────────────┐
│   ORCHESTRATOR       │
│                     │
│  ┌───────────────┐  │
│  │ Approval      │  │
│  │ Executor     │  │
│  └──────┬────────┘  │
│         │            │
│         ├────────────┘
│         ↓
│  ┌───────────────┐  │
│  │ MCP Servers   │  │
│  ├───────────────┤  │
│  │ Email         │  │
│  │ LinkedIn      │  │ ← NEW
│  │ [future...]   │  │
│  └───────────────┘  │
└─────────────────────┘
         ↓
   memory/Done/ + memory/Logs/


════════════════════════════════════════════════════════════════════════════════


SAMPLE TIMELINE:

00:00 – User drops file in Inbox
00:01 – Watcher detects file
00:02 – Skills executed, Plan.md created
00:03 – LinkedIn approval request created
00:04 – Human reviews request
00:05 – Human approves (moves to Approved/)
00:35 – Approval Executor detects approval (30s poll)
00:36 – LinkedIn MCP Server posts to LinkedIn
00:45 – Post live, audit log created, archived to Done/

TOTAL TIME: ~45 minutes (mostly waiting for human approval)


════════════════════════════════════════════════════════════════════════════════


SILVER TIER CAPABILITIES SUMMARY:

✅ Multiple Watchers (Gmail, Filesystem, Approval)
✅ HITL Approval System (Pending → Approved → Execute)
✅ MCP Servers (Email, LinkedIn)
✅ Agent Skills (4 and growing)
✅ Plan.md Generation (complex task planning)
✅ Audit Logging (JSONL format)
✅ Modular, extensible architecture
✅ 100% Bronze compatibility
✅ Zero breaking changes


READY FOR NEXT STEP: Basic Scheduling
