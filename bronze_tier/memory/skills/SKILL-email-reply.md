# Email Reply Generator Skill

> **Skill Type:** Response Generation | **Trigger:** email, reply, respond, question, query

---

## Purpose

Generate professional, polite, and contextually appropriate reply drafts for incoming emails and messages. This skill analyzes the incoming message, determines the appropriate tone, and creates a draft response.

---

## When to Use This Skill

**Auto-triggered when:**
- Message contains: "reply", "respond", "answer", "question"
- Email is addressed directly to the recipient
- Customer query or request detected
- Meeting request or scheduling inquiry

**Channel applicability:**
- ✅ Email (Inbox)
- ✅ WhatsApp messages
- ✅ General task messages

---

## Skill Logic

### Step 1: Analyze Message Tone

**Determine:**
- **Formal:** Business inquiries, client requests, professional context
- **Casual:** Internal team messages, colleagues, known contacts
- **Urgent:** Deadline mentions, "asap", "emergency"
- **Friendly:** Thank you, greetings, positive language

### Step 2: Identify Response Type

| Input Pattern | Response Type |
|---------------|---------------|
| Question/Query | Informational answer |
| Meeting request | Scheduling response |
| Complaint | Empathetic + solution |
| Thank you | Acknowledgment |
| Task request | Confirmation + timeline |

### Step 3: Generate Reply Draft

**Structure:**
```
1. Greeting (appropriate tone)
2. Acknowledge receipt
3. Address main points
4. Provide answer/solution/next steps
5. Professional closing
```

---

## Response Templates

### Formal Email (Client/Business)

**Input:** "When can you deliver the project?"

**Draft:**
```
Dear [Sender Name],

Thank you for your email regarding the project delivery timeline.

I have reviewed your request and would like to confirm that we are on track to deliver by [Date]. Our team is currently in the final stages of [specific stage].

Should you have any questions or require further clarification, please don't hesitate to reach out.

Best regards,
[Your Name]
```

### Casual Message (Team/Colleague)

**Input:** "Hey, are we still meeting at 3?"

**Draft:**
```
Hi [Name],

Yes, the meeting is still on for 3 PM today. I'll see you in the conference room.

Looking forward to it!
```

### Urgent Request

**Input:** "URGENT: Server down, need help!"

**Draft:**
```
Hi [Name],

I've received your urgent message about the server issue. I'm looking into this right now and will get back to you within the next 15 minutes with an update.

Thank you for bringing this to my attention immediately.

Best,
[Your Name]
```

### Meeting Scheduling

**Input:** "Can we schedule a call this week?"

**Draft:**
```
Dear [Name],

Thank you for reaching out. I'd be happy to schedule a call with you this week.

I'm available on:
- Tuesday: 2 PM - 5 PM
- Wednesday: 10 AM - 12 PM
- Thursday: 3 PM - 6 PM

Please let me know what time works best for you, and I'll send a calendar invite.

Best regards,
[Your Name]
```

---

## Output Format

**Generated reply should include:**
```markdown
# Draft Reply

**To:** [Sender Name]
**Subject:** Re: [Original Subject]
**Tone:** [Formal/Casual/Urgent]

---

[Drafted response text]

---

**Notes for review:**
- [Any points requiring human input]
- [Questions to clarify]
- [Suggested attachments]
```

---

## Examples

### Example 1: Customer Inquiry

**Input Message:**
```
From: customer@company.com
Subject: Product Pricing Question

Hi, I'm interested in your enterprise plan. What's the pricing for 50 users?
```

**Skill Output:**
```markdown
# Draft Reply

**To:** customer@company.com
**Subject:** Re: Product Pricing Question
**Tone:** Formal

---

Dear Customer,

Thank you for your interest in our enterprise plan!

For 50 users, our enterprise plan is priced at $X per user/month, which includes:
- Full feature access
- Priority support
- Custom integrations
- Dedicated account manager

I'd be happy to schedule a demo to discuss your specific requirements and explore any customization options.

Would you be available for a 15-minute call this week?

Best regards,
Sales Team

---

**Notes for review:**
- Insert actual pricing before sending
- Consider offering a trial period
- Attach enterprise plan brochure
```

---

### Example 2: Team Coordination

**Input Message:**
```
From: john@company.com
Subject: Project Update

Hey, quick update on the Q1 report - I'll have the final numbers by end of day. Can you review them tomorrow?
```

**Skill Output:**
```markdown
# Draft Reply

**To:** john@company.com
**Subject:** Re: Project Update
**Tone:** Casual

---

Hi John,

Thanks for the update! That sounds great.

I'll be available to review the Q1 report numbers tomorrow morning. Send them over when ready and I'll take a look before our team meeting.

Great work staying on schedule!

Best,
[Your Name]

---

**Notes for review:**
- No additional input needed
- Reminder: Team meeting at 10 AM tomorrow
```

---

## Integration Notes

**Used in skill chain:**
1. **After:** SKILL-classify (identifies message type)
2. **Before:** SKILL-routing (determines where to route)

**Outputs to:**
- Draft reply field in action notification
- Suggested response section
- MOVE_TO decision context

---

## Configuration

**Variables to customize:**
- `COMPANY_NAME` – Your company name
- `DEFAULT_SIGNATURE` – Standard email signature
- `BUSINESS_HOURS` – Working hours for scheduling
- `RESPONSE_TIME` – Expected response time (e.g., "within 24 hours")

---

*Email Reply Generator Skill – Version 1.0*
*Last Updated: 2026-02-28*
