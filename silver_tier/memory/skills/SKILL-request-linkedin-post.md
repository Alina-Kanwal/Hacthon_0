# Agent Skill: Request LinkedIn Post

> **Skill Type:** HITL Request | **Trigger:** When LinkedIn post needs to be published

---

## Purpose

Create a Human-in-the-Loop (HITL) approval request for posting content to LinkedIn.

**This skill does NOT post directly.** It creates an approval request in `memory/Pending_Approval/` and waits for human approval before the post is published.

---

## When to Use This Skill

Use this skill when you need to post content to LinkedIn for business purposes.

**Examples:**
- Share company news or announcements
- Publish industry insights or thought leadership
- Promote product launches or updates
- Share event announcements
- Post professional achievements or milestones

---

## How This Skill Works

1. **Create approval request folder** in `memory/Pending_Approval/`
2. **Write 3 files:**
   - `proposed_action.md` – What post will contain, risks, safety checks
   - `action_payload.json` – Exact post data (text, hashtags, image)
   - `reasoning.md` – Why you think this post is valuable
3. **STOP** – Do not post to LinkedIn
4. **Wait** for human to review and approve
5. **If approved** – Approval Executor will post via MCP server
6. **If rejected** – Human may provide feedback for correction

---

## Approval Request Format

### Folder Name

```
pending_LINKEDIN-POST_YYYYMMDD_HHMMSS_{slug}/
```

**Example:** `pending_LINKEDIN-POST_20260303_150000_q1-announcement/`

### File 1: proposed_action.md

```markdown
# Proposed Action: Post to LinkedIn

**Action Type:** LINKEDIN-POST
**Priority:** {MEDIUM/HIGH}
**Risk Level:** HIGH
**Proposed by:** Digital FTE (Claude)
**Created:** {timestamp}

---

## What This Action Does

Posts content to LinkedIn feed:
- **Post Text:** {excerpt of post content}
- **Hashtags:** {list of hashtags}
- **Image:** {yes/no}

---

## Why This Needs Human Approval

- **Public-facing content** – Represents company/brand publicly
- **Cannot be easily undone** – Once posted, visible to all connections
- **Affects professional reputation** – Requires careful review
- **LinkedIn ToS considerations** – Automation may violate terms

---

## Safety Checks

- [ ] Content aligns with company values
- [ ] No sensitive or confidential information
- [ ] Tone is professional and appropriate
- [ ] Hashtags are relevant and not excessive
- [ ] No typos or grammatical errors
- [ ] Image is appropriate (if applicable)
- [ ] Complies with LinkedIn guidelines

---

## Potential Risks

1. **Brand damage** – Inappropriate content could harm reputation
2. **Legal issues** – Confidential data or IP disclosed
3. **LinkedIn ToS violation** – Automation may trigger account issues
4. **Professional reputation** – Poor quality content reflects poorly

---

## Content Review

**Post Preview:**
```
{Full post text content}

{Hashtags}
```

**Engagement Expectations:**
- Expected likes/comments: {estimate}
- Target audience: {description}
- Call to action: {if any}

---

## Alternative Approaches Considered

1. **Post manually** – [REJECTED/ACCEPTED]: [Reason]
2. **Use official LinkedIn API** – [REJECTED/ACCEPTED]: [Reason]
3. **Schedule for different time** – [REJECTED/ACCEPTED]: [Reason]

---

## Execution Plan (If Approved)

1. Load post content from `action_payload.json`
2. Validate content length and format
3. Post via LinkedIn MCP Server (Playwright)
4. Log to audit log
5. Move approval folder to Done/ with execution results
6. Return LinkedIn post URL

---

## LinkedIn Guidelines Compliance

This post:
- [ ] Is professional in tone
- [ ] Provides value to audience
- [ ] Is not spam or self-promotional only
- [ ] Does not violate LinkedIn's User Agreement
- [ ] Does not contain misleading information
- [ ] Respects intellectual property rights

---

**Approval Decision:** _[PENDING]_
**Reviewer:** _[YOUR NAME HERE]_
**Review Date:** _[TO BE FILLED]_
**Comments:** _[ADD YOUR FEEDBACK HERE]_

---

**If Approved:** Move this entire folder to `memory/Approved/`
**If Rejected:** Move this entire folder to `memory/Rejected/` with reason
```

### File 2: action_payload.json

```json
{
  "action_type": "LINKEDIN-POST",
  "action_id": "LINKEDIN-POST_20260303_150000_slug",
  "created": "2026-03-03T15:00:00",
  "created_by": "Digital FTE",
  "payload": {
    "post_text": "Excited to announce our Q1 results! 🚈 23% YoY growth thanks to our amazing team and loyal customers. Grateful for this journey! #Growth #Sales #B2B",
    "image_path": "/path/to/image.png",
    "hashtags": ["#Growth", "#Innovation", "#B2B"]
  },
  "execution_parameters": {
    "mcp_server": "linkedin-mcp-server",
    "timeout_seconds": 60,
    "retry_attempts": 2
  }
}
```

### File 3: reasoning.md

```markdown
# Reasoning for LinkedIn Post

## Context

{Background about why this LinkedIn post is needed}

## Analysis

**Task:** Post to LinkedIn
**Urgency:** {urgency level}
**Complexity:** {complexity level}

**Why Automated:**
- {Reason 1}
- {Reason 2}

**Why HITL Required:**
- Public-facing content
- Cannot be easily undone
- Professional reputation at stake
- LinkedIn ToS considerations

## Information Sources

1. **Source 1** – {What info was used}
2. **Source 2** – {What info was used}

## Confidence Level

**Overall Confidence:** {XX}%

**Breakdown:**
- Content appropriate: {XX}%
- Timing appropriate: {XX}%
- Will resonate with audience: {XX}%

## Alternatives Considered

1. **Manual post** – [REJECTED/ACCEPTED]: [Reason]
2. **Use scheduling tool** – [REJECTED/ACCEPTED]: [Reason]

## Recommendation

**Proceed with HITL approval.** {Brief justification}

---

**Generated by:** Digital FTE (Claude Code + Ollama)
**Timestamp:** {timestamp}
```

---

## Content Best Practices

### DO Post

✅ **Professional insights** – Industry trends, analysis, tips
✅ **Company news** – Achievements, milestones, updates
✅ **Value-driven content** – Educational, informative, helpful
✅ **Engaging questions** – Prompt discussion and comments
✅ **Visual content** – Images, charts, infographics
✅ **Team celebrations** – Employee achievements, company culture
✅ **Thought leadership** – Your unique perspective

### DON'T Post

❌ **Pure promotion** – Constant self-promotion without value
❌ **Controversial topics** – Politics, religion, divisive issues
❌ **Personal matters** – Unless it's a personal account
❌ **Spam** – Repetitive, low-value content
❌ **Misleading info** – False or exaggerated claims
❌ **Confidential data** – Internal company information
❌ **Negative content** – Complaints, criticism of competitors

---

## Post Structure Template

```
{Hook - attention grabber}

{Body - main content, 1-3 short paragraphs}

{Value - what readers get from this}

{CTA - call to action or question}

{Hashtags - 3-5 relevant hashtags}
```

---

## Success Criteria

The post is successful when:
- ✅ Content is professional and appropriate
- ✅ Provides value to target audience
- ✅ Aligns with company brand voice
- ✅ Complies with LinkedIn guidelines
- ✅ Generates engagement (likes, comments, shares)

After posting:
- ✅ LinkedIn post URL returned
- ✅ Audit log shows SUCCESS
- ✅ Approval folder moved to Done/

---

## Troubleshooting

### Post Not Publishing After Approval

**Check:**
1. LinkedIn credentials configured in `.env`
2. Approval Executor is running
3. Playwright is installed (`pip install playwright`)
4. Chromium browser installed (`playwright install chromium`)
5. `action_payload.json` has correct format
6. Audit log shows error details

### Content Too Long

**Solution:**
- Shorten to under 3000 characters
- Move extra content to first comment
- Create article instead

### LinkedIn Account Issues

**Solution:**
- STOP using automation immediately
- Review LinkedIn's Terms of Service
- Contact LinkedIn support if account restricted
- Consider manual posting or official API

---

## Integration Notes

**Skill Chain Position:**
- **After:** SKILL-classify, SKILL-priority, SKILL-create-plan-md
- **Before:** Final action submission

**Dependencies:**
- Requires `memory/Pending_Approval/` folder
- Requires Approval Executor to be running
- Requires LinkedIn MCP Server configured

**Triggers:**
- Watcher detects "post to linkedin" keyword
- Plan.md specifies LinkedIn post as step
- Scheduled content requires posting
- Manual request from human

---

## Safety Rules

1. **NEVER post directly** – Always create approval request
2. **ALWAYS include reasoning** – Explain why post is valuable
3. **PROOFREAD content** – Check for typos and grammar
4. **VERIFY no confidential data** – Ensure no sensitive information
5. **CONSIDER timing** – Post at optimal times for engagement
6. **PROVIDE context** – Help human reviewer understand background

---

*Agent Skill: Request LinkedIn Post – Version 1.0.0*
*Last Updated: 2026-03-03*
