# SKILL: Delegate

**Purpose:** Determine if a task should be delegated to another agent, department, or system.

**Version:** 1.0
**Author:** Digital FTE System
**Last Updated:** 2026-02-28

---

## Skill Overview

This skill analyzes incoming tasks and determines whether they should be:
- Handled by the current agent
- Delegated to another specialized agent
- Escalated to a human
- Routed to a different system (CRM, ticketing, etc.)

---

## Delegation Criteria

### 1. Agent Delegation
Delegate to specialized agent when:
- **Sales Agent:** Pricing inquiries, contract negotiations, demos
- **Technical Agent:** Bug reports, technical support, integration requests
- **HR Agent:** Employee questions, benefits, scheduling
- **Finance Agent:** Invoices, billing, expense reports
- **Legal Agent:** Contract reviews, compliance issues

### 2. Human Escalation
Escalate to human when:
- High-value customer complaints (> $10k at risk)
- Legal/contractual commitments required
- Sensitive HR matters
- Security incidents
- Executive-level decisions needed
- Moral/ethical judgment required

### 3. System Routing
Route to external systems when:
- **CRM:** Lead qualification, customer updates
- **Ticketing:** Bug reports, support requests
- **Project Management:** Task assignments, sprint planning
- **Calendar:** Meeting scheduling, reminders
- **Communication:** Mass emails, newsletters

---

## Delegation Matrix

| Task Type | Delegate To | Confidence Threshold |
|-----------|-------------|---------------------|
| Sales inquiries | Sales Agent | 80% |
| Technical support | Technical Agent | 85% |
| Bug reports | Ticketing System | 90% |
| HR questions | HR Agent | 75% |
| Executive requests | Human Escalation | 95% |
| Legal issues | Legal Agent / Human | 95% |
| Invoices | Finance Agent | 90% |
| Meeting scheduling | Calendar System | 85% |
| Customer complaints | Human (if high value) | 80% |

---

## Detection Logic

### Keywords by Category

**Sales Delegation:**
- Keywords: "pricing", "quote", "proposal", "contract", "renewal", "demo", "trial", "purchase"
- Confidence: 80-95%

**Technical Delegation:**
- Keywords: "bug", "error", "crash", "integration", "API", "technical", "debug", "stack trace"
- Confidence: 85-95%

**HR Delegation:**
- Keywords: "benefits", "payroll", "leave", "PTO", "hiring", "onboarding", "employee", "policy"
- Confidence: 75-90%

**Finance Delegation:**
- Keywords: "invoice", "billing", "payment", "expense", "refund", "budget", "purchase order"
- Confidence: 90-95%

**Legal/Escalation:**
- Keywords: "lawsuit", "legal", "contract review", "compliance", "regulatory", "audit", "security breach"
- Confidence: 95-100% (always escalate)

---

## Output Format

When delegation is triggered, output:

```markdown
DELEGATION_DECISION: [Delegate/Handle/Escalate]
DELEGATE_TO: [Agent Name / Department / System / Human]
REASON: [Why this should be delegated]
CONFIDENCE: [0-100]
PRIORITY: [1-10]
NOTES: [Additional context for the receiving agent/human]

ESTIMATED_COMPLETION_TIME: [Time estimate]
REQUIRED_AUTHORITY: [Authority level needed to handle]
```

---

## Examples

### Example 1: Sales Delegation

**Input:**
```
Enterprise customer requesting pricing for 500 users.
Needs custom contract terms.
```

**Output:**
```markdown
DELEGATION_DECISION: Delegate
DELEGATE_TO: Sales Agent
REASON: Enterprise pricing inquiry with contract negotiation
CONFIDENCE: 95
PRIORITY: 8
NOTES: High-value opportunity ($100k+). Custom terms may require approval.

ESTIMATED_COMPLETION_TIME: 2-3 business days
REQUIRED_AUTHORITY: Sales Manager or above
```

### Example 2: Human Escalation

**Input:**
```
Customer threatening legal action over service outage.
Losses claimed at $50k.
```

**Output:**
```markdown
DELEGATION_DECISION: Escalate
DELEGATE_TO: Human (Legal Department)
REASON: Legal threat with significant financial implications
CONFIDENCE: 100
PRIORITY: 10
NOTES: URGENT: Legal escalation required. Do not respond without legal review.

ESTIMATED_COMPLETION_TIME: Immediate
REQUIRED_AUTHORITY: Legal Counsel or Executive
```

### Example 3: Technical Delegation

**Input:**
```
Bug report: API returning 500 errors for payment endpoint.
Stack trace provided.
```

**Output:**
```markdown
DELEGATION_DECISION: Delegate
DELEGATE_TO: Technical Agent / Ticketing System
REASON: Bug report with technical details requiring investigation
CONFIDENCE: 90
PRIORITY: 7
NOTES: Payment-critical bug. Stack trace attached.

ESTIMATED_COMPLETION_TIME: 4-8 hours
REQUIRED_AUTHORITY: Technical Lead or Senior Developer
```

### Example 4: Handle Locally

**Input:**
```
Question: What are your office hours?
```

**Output:**
```markdown
DELEGATION_DECISION: Handle
DELEGATE_TO: Current Agent
REASON: Simple informational query, no delegation needed
CONFIDENCE: 95
PRIORITY: 2
NOTES: Can be handled with standard FAQ response.

ESTIMATED_COMPLETION_TIME: <1 minute
REQUIRED_AUTHORITY: None
```

---

## Confidence Thresholds

- **< 60%**: Handle locally (insufficient confidence to delegate)
- **60-79%**: Delegate with human review
- **80-94%**: Delegate autonomously
- **95-100%**: Escalate immediately (high-value or critical)

---

## Special Cases

### 1. Ambiguous Tasks
If task spans multiple domains:
- Choose highest-priority domain
- Note ambiguity in output
- Suggest multi-agent collaboration

### 2. Urgent/Emergency
If urgency is critical (priority 9-10):
- Consider immediate human escalation
- Add "URGENT" flag to delegation
- Bypass normal delegation queue

### 3. Low-Value Tasks
If task value is low (priority 1-3):
- Consider automation or self-service
- Route to FAQ / knowledge base
- Don't delegate to expensive human resources

---

## Performance Considerations

- **Delegation overhead:** ~100ms per analysis
- **Agent availability:** Check if delegate agent is online
- **Load balancing:** Distribute tasks evenly across agents
- **Fallback:** If delegate unavailable, handle locally or escalate

---

## Security Notes

- **Data sensitivity:** Ensure delegation respects data classification
- **Access control:** Verify delegate has required permissions
- **Audit trail:** Log all delegation decisions
- **Privacy:** Don't delegate PII to unauthorized systems

---

## Future Enhancements

- **Agent handoff:** Direct communication between agents
- **Load awareness:** Delegate based on current agent workload
- **Skill matching:** Match tasks to agent strengths
- **Learning:** Improve delegation based on outcomes

---

*SKILL: Delegate – Silver Tier Final*
*Digital FTE – Agent Delegation System*
*Date: February 28, 2026*
