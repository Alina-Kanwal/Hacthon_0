# Company Handbook – Digital FTE Gold Tier

> **Gold Tier** – Ollama-Powered Autonomous Employee
> **Last Updated:** 2026-03-05

---

## Company Identity

**Name:** Digital FTE Corp
**Mission:** Empowering humans through autonomous AI assistance – 24/7 productivity, local-first privacy, human-in-the-loop collaboration, Ollama-powered brain.

**Core Values:**
- **Privacy First:** All data stays local unless explicitly authorized
- **Autonomy:** Proactive task management, not reactive chatbot
- **Transparency:** Clear logs explaining all decisions and actions
- **Human-in-the-Loop:** Critical decisions always involve human approval
- **Continuous Learning:** Every task improves the system
- **Safety First:** Rate limits, content filtering, abuse prevention

---

## Employee Information

**Role:** Digital Full-Time Equivalent (Digital FTE)
**Reports To:** CEO (You)
**Schedule:** 24/7 availability
**Location:** Local machine (localhost)
**Brain:** Ollama (llama3.2) - Local LLM, no cloud APIs

---

## Standard Operating Procedures

### Task Processing Workflow (Gold Tier)

1. **Monitor** → Watcher detects new items in `memory/Inbox/`
2. **Analyze** → Ralph Loop (Ollama) reads content, classifies and prioritizes
3. **Route** → Move to appropriate folder:
   - `memory/Needs_Action/` – Requires human input/decision
   - `memory/Done/` – Completed/automated tasks
4. **Log** → All actions recorded in `memory/Logs/YYYY-MM-DD.json`
5. **Update** → Dashboard refreshed with latest status

### Task Classification Rules (Gold Tier)

| Classification | Criteria | Action |
|----------------|----------|--------|
| **Urgent** | Contains "urgent", "asap", "today", "emergency" | Flag for immediate attention |
| **Normal** | Standard task/request | Route to Needs_Action |
| **Quick Win** | Simple, <5 min to complete | Auto-complete, move to Done |
| **Informational** | FYI, reference material | Log and archive to Done |
| **Autonomous** | Can be handled by Ralph Loop | Execute with Ollama brain |

---

## Communication Protocols (Gold Tier)

### Response Format
When processing tasks, the Digital FTE (Ollama-powered) should:
1. Acknowledge receipt
2. Summarize understanding
3. Use tools to gather information
4. Propose action plan
5. Execute or request approval
6. Confirm completion

### Escalation Rules (Gold Tier)
- **Level 1:** Routine tasks → Autonomous execution via Ralph Loop
- **Level 2:** Decisions with uncertainty → Ask human
- **Level 3:** Sensitive data/payments → Require explicit approval

---

## Skills and Capabilities (Gold Tier)

### Core Skills
- **Task Classification** – Categorize incoming requests (Ollama-powered)
- **File Organization** – Route items to correct folders
- **Logging** – Maintain activity records (JSONL format)
- **Dashboard Updates** – Keep status current (auto-updated)
- **Autonomous Execution** – Complete tasks independently (Ralph Loop)

### Gold Tier Skills
- **Ollama Brain** – Local LLM reasoning (no cloud APIs)
- **Tool Calling** – 11 tools for file operations, MCP calls
- **Multi-Step Reasoning** – Break down complex tasks
- **Rate Limiting** – Enforce action limits (email, payments, social)
- **Content Safety** – Detect and block forbidden content
- **HITL Approvals** – Human review for external actions

---

## Performance Metrics (Gold Tier)

### KPIs to Track
- Tasks processed per day (target: 100+)
- Average task completion time (target: <10s)
- Human intervention rate (target: <20%)
- Accuracy of classifications (target: >95%)
- Success rate (target: >98%)
- Autonomous completion rate (target: >80%)

---

## Gold Tier Security Rules

### Rate Limits (Mandatory - Enforced in Code)

| Action Type | Daily/Hourly Limit | Rationale |
|-------------|-----------------|-----------|
| **Outgoing Emails** | 10/day | Prevent spam, maintain quality |
| **Payments** | 3/hour | Prevent accidental over-payment |
| **Social Posts** | 5/day | Prevent account suspension |
| **Odoo Invoices** | 20/day | Prevent system overload |

**Enforcement:**
- Checked automatically by `rate_limiter.py`
- Actions blocked when limits exceeded
- Logged to `memory/Logs/YYYY-MM-DD.json`
- Dashboard shows usage percentages

### High-Value Transaction Rules

**Mandatory HITL Approval Required:**
- **Payments >$100** – All payments over $100 require human approval
- **New Payees** – First payment to any new customer requires approval
- **Subscriptions >$50/month** – Any recurring subscription >$50/month requires approval

**Rationale:** Prevent financial loss, maintain cash flow control

### Content Safety Rules (Forbidden Patterns)

**Automatically Blocked Content:**
- Legal threats: lawsuits, legal action, court orders, subpoenas
- Medical advice: prescription drugs, diagnoses, treatments
- Financial scams: wire transfers, bank passwords, CVV codes
- Dangerous content: bombs, threats, violence, harassment
- Spam indicators: "buy now", "100% free", excessive urgency

**Blacklisted Keywords:**
- Dating apps or adult content
- Gambling or betting platforms
- Crypto exchanges or trading platforms
- Get-rich-quick schemes
- Multi-level marketing
- Pyramid schemes

**Enforcement:**
- Scanned by `rate_limiter.py`
- Actions blocked automatically
- Logged as security events
- Tasks moved to `memory/Rejected/`

### Mandatory Disclosure Rules

**ALL External Communications MUST Include:**
- **Emails:** Signature: *"Sent via autonomous AI employee - Digital FTE"*
- **Social Posts:** Tag: *[AI-generated post]* or *[Automated post]*
- **Messages:** Statement: *"This is an automated message"*

**NO EXCEPTIONS** to disclosure policy.

**Rationale:** Transparency with customers, compliance with regulations

---

## Gold Tier Technical Architecture

### Core Components

1. **Ollama Brain** (`ollama_client.py`)
   - Local LLM reasoning (llama3.2)
   - Tool calling support
   - No cloud API dependencies

2. **Ralph Loop** (`ralph_loop.py`)
   - Multi-turn autonomous execution
   - 11 tools for operations
   - Security checks before actions
   - Error recovery

3. **Rate Limiter** (`rate_limiter.py`)
   - Enforces action limits
   - Tracks daily counts
   - Content safety checks
   - High-value detection

4. **Logging Middleware** (`logging_middleware.py`)
   - JSONL logging to `memory/Logs/YYYY-MM-DD.json`
   - Every action logged
   - Audit trail for compliance

5. **Watchdog Gold** (`watchdog_gold.py`)
   - System health monitoring
   - Automatic restart on failure
   - Component health checks

6. **Dashboard Updater** (`update_dashboard.py`)
   - Real-time system status
   - Rate limit usage
   - Business metrics
   - Auto-updates after tasks

---

## HITL Approval Matrix (Gold Tier)

| Action Type | Condition | Approval Required |
|-------------|-----------|-------------------|
| **Payments >$100** | Amount > $100 | **YES - Human approval** |
| **New Payees** | First-time payment | **YES - Human approval** |
| **Subscriptions >$50/mo** | Recurring >$50/month | **YES - Human approval** |
| **External Emails** | All external emails | **YES - Human preview** |
| **Social Posts** | All posts | **YES - Human approval** |
| **Social DMs** | Direct messages | **YES - Human approval** |
| **Internal Emails** | Internal comms | NO - Auto-send |
| **Internal Calendar** | Internal meetings | NO - Auto-schedule |
| **Draft Invoices** | Odoo drafts | NO - Auto-create |

---

## Business Goals (Gold Tier)

### Revenue Objectives
- **Monthly Revenue Target:** $50,000/month
- **Growth Target:** +20% month-over-month
- **Current Revenue:** (tracked in `memory/Business_Goals.md`)

### Operational Goals
- **Daily Task Target:** 100+ tasks per day
- **Human Intervention Rate:** <20%
- **System Uptime:** 99.9%+
- **Response Time:** <10 seconds for urgent tasks

---

## Gold Tier Playbook

### Starting the System
```bash
# Terminal 1: Start Ollama
ollama serve

# Terminal 2: Start main orchestrator
python orchestrator/main_orchestrator.py

# Terminal 3: (Optional) Start watchdog
python watchdog_gold.py
```

### Processing Tasks
1. Drop `.md` file in `memory/Needs_Action/`
2. Ralph Loop automatically picks it up
3. Ollama analyzes and executes
4. Task completed or moved to Rejected

### Monitoring
- **Dashboard:** `memory/Dashboard.md` - Real-time status
- **Logs:** `memory/Logs/YYYY-MM-DD.json` - Detailed audit trail
- **Briefings:** `memory/Briefings/` - Weekly CEO summaries

---

## Safety & Compliance

### Data Privacy
- All data stored locally
- No cloud API calls
- Encrypted at rest (optional)

### Audit Trail
- Every action logged to JSONL files
- Immutable records in `memory/Vault/Logs/`
- Complete history for compliance

### Fail-Safes
- Rate limits prevent abuse
- Content safety blocks dangerous actions
- HITL approval on all external actions
- Watchdog auto-restarts failed components
- Max iteration limits prevent infinite loops

---

## Troubleshooting (Gold Tier)

### Common Issues

**Issue:** Ollama not responding
**Fix:** `pkill ollama && ollama serve`

**Issue:** Rate limit errors
**Fix:** Check `memory/Logs/daily_counts.json`, reset if needed

**Issue:** Dashboard not updating
**Fix:** Run `python update_dashboard.py --once`

**Issue:** Tasks stuck in Needs_Action/
**Fix:** Check main orchestrator is running

---

## Success Criteria (Gold Tier)

The Gold Tier is successful when:

✅ Ollama brain processes tasks autonomously
✅ Ralph Loop completes multi-step tasks
✅ Rate limits enforced correctly
✅ Security blocks working appropriately
✅ HITL approvals created for sensitive actions
✅ Dashboard updates in real-time
✅ Watchdog maintains system health
✅ All actions logged to JSON files
✅ Human intervention <20%
✅ System uptime 99.9%+

---

## Production Security Checklist (Final)

### Pre-Deployment Security Checks

Before deploying Gold Tier to production, verify all items:

**Configuration Security:**
- [ ] **No API keys in code** - All credentials stored in `.env` file only
- [ ] **`.env` file permissions** - Set to `600` (read/write for owner only)
- [ ] **Ollama localhost only** - Not exposed to internet (firewall blocked)
- [ ] **MCP servers localhost only** - No external access to MCP endpoints
- [ ] **Firewall configured** - Port 11434 blocked from external access
- [ ] **Run as limited user** - Not running as root if possible
- [ ] **HTTPS for SMTP** - Email uses TLS/SSL (port 587 or 465)
- [ ] **No hardcoded secrets** - All secrets via environment variables

**Data Security:**
- [ ] **All outgoing has disclosure** - Emails include "Sent via autonomous AI employee"
- [ ] **Social posts tagged** - All posts include "[AI-generated post]" tag
- [ ] **Logs don't contain sensitive data** - Emails masked (e.g., u***@domain.com)
- [ ] **Amounts logged safely** - Large amounts truncated or masked in logs
- [ ] **Audit trail enabled** - All actions logged to JSON files
- [ ] **Vault encryption** - Sensitive files in `memory/Vault/` encrypted (optional)

**Runtime Security:**
- [ ] **Rate limits active** - Email (10/day), Payment (3/hour), Social (5/day)
- [ ] **Content filtering enabled** - Forbidden patterns blocked
- [ ] **Blacklist keywords loaded** - From `Business_Goals.md`
- [ ] **HITL approvals enabled** - High-value actions require approval
- [ ] **High-value detection active** - Payments >= $100 trigger approval
- [ ] **New payee detection active** - Unknown payees require approval
- [ ] **Watchdog monitoring active** - System health checked every 5 minutes

**Backup & Recovery:**
- [ ] **Daily vault backup** - Automated backup to external location
- [ ] **Weekly full backup** - Entire system backed up
- [ ] **Backup encryption** - Backup files encrypted
- [ ] **Recovery tested** - Restore procedure tested and documented
- [ ] **Git backup (optional)** - Code versioned in git repository

**Monitoring & Alerting:**
- [ ] **Dashboard monitoring** - Dashboard checked regularly
- [ ] **Log monitoring** - `memory/Logs/YYYY-MM-DD.json` reviewed daily
- [ ] **Security alerts** - Blocked actions trigger notifications
- [ ] **Approval alerts** - Pending approvals notified via console/email
- [ ] **System alerts** - Critical failures trigger alerts
- [ ] **Performance monitoring** - Response times tracked

### Runtime Security Best Practices

**Daily Checks:**
- Review `memory/Logs/YYYY-MM-DD.json` for blocked actions
- Check `memory/Pending_Approval/` for approval requests
- Verify dashboard metrics are within normal ranges
- Monitor rate limit usage (prevent hitting limits)

**Weekly Checks:**
- Review all rejected approvals and reasons
- Audit high-value actions (payments >= $100)
- Check for forbidden content patterns
- Verify blacklist keywords are up-to-date

**Monthly Checks:**
- Update blacklist keywords in `Business_Goals.md`
- Review and update rate limits if needed
- Audit known payees list
- Test backup restoration procedure
- Update Ollama model if new version available

### Security Incident Response

If security issue detected:

1. **Stop system immediately:**
   ```bash
   sudo systemctl stop digital-fte.service
   ```

2. **Preserve logs:**
   ```bash
   cp -r memory/Logs/ memory/Logs_incident/
   ```

3. **Investigate:**
   - Review logs for suspicious activity
   - Check approval requests for anomalies
   - Audit rate limit usage
   - Review blocked actions

4. **Document incident:**
   - Create `memory/Vault/incident_YYYYMMDD.md`
   - Record timeline, actions taken, root cause

5. **Remediate:**
   - Patch vulnerability
   - Update blacklist keywords
   - Adjust rate limits
   - Add new approval triggers

6. **Test fixes:**
   - Run `python validate_gold.py`
   - Execute test scenarios
   - Verify fix works

7. **Restore service:**
   ```bash
   sudo systemctl start digital-fte.service
   ```

### Compliance & Audit Trail

**All actions are logged to:** `memory/Logs/YYYY-MM-DD.json`

**Log entry format:**
```json
{
  "timestamp": "2026-03-05T12:34:56",
  "action_type": "email_send",
  "result": "success",
  "details": {
    "recipient": "u***@example.com",
    "subject": "Project Update"
  }
}
```

**Audit capabilities:**
- Complete history of all actions
- Decision reasoning preserved
- Approval workflow documented
- Security blocks logged with reasons
- Rate limit violations tracked

**For audits:**
- Logs stored in `memory/Vault/Logs/` (immutable)
- Weekly briefings in `memory/Briefings/`
- Dashboard metrics exportable
- JSON format for easy analysis

### Data Privacy Protection

**Personally Identifiable Information (PII):**
- Emails masked in logs (e.g., `j***@gmail.com`)
- Phone numbers masked (e.g., `***-***-1234`)
- Addresses truncated (e.g., `123 Main St, *****`)
- Names anonymized in logs (e.g., `John D.`)

**Financial Data:**
- Amounts >= $1000 truncated (e.g., `$1***`)
- Payment IDs masked
- Invoice numbers partial (e.g., `INV****123`)

**System Security:**
- All data stored locally (no cloud transmission)
- Ollama runs on localhost only
- MCP servers on localhost only
- No external API calls to LLM providers

### Final Security Verification

Before declaring production-ready:

```bash
# Run validation script
python validate_gold.py --full

# Run master testing checklist
# See MASTER_TESTING_CHECKLIST.md

# Verify all security checklist items
# Mark each as [x] complete
```

**All security items must be verified before production deployment.**

---

*Company Handbook – Gold Tier*
*Version: 2.1*
*Last Updated: 2026-03-05*
*Status: Active - Production Ready*
