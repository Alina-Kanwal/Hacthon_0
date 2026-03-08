# LinkedIn MCP Server – Documentation

## Overview

The LinkedIn MCP Server provides a browser automation interface for posting content to LinkedIn after HITL (Human-in-the-Loop) approval.

## ⚠️ CRITICAL WARNINGS

### LinkedIn Terms of Service

**AUTOMATED POSTING TO LINKEDIN MAY VIOLATE THEIR TERMS OF SERVICE.**

This implementation uses browser automation (Playwright) which:
- May violate LinkedIn's User Agreement
- Could result in account suspension or banning
- Should only be used for legitimate business purposes
- Requires careful consideration of LinkedIn's guidelines

### Recommended Alternatives

For production use, consider:
1. **LinkedIn Marketing API** – Official API for content posting
2. **LinkedIn Developer Platform** – Build approved integrations
3. **Social Media Management Tools** – Hootsuite, Buffer, etc.

### If You Must Use This

- ⚠️ Only post content you have rights to post
- ⚠️ Respect rate limits (don't post too frequently)
- ⚠️ Ensure all content complies with LinkedIn guidelines
- ⚠️ Use HITL approval (built-in) for every post
- ⚠️ Consider using session cookies instead of password
- ⚠️ Test with a personal account first

## Configuration

### Required Environment Variables

```bash
# LinkedIn Credentials
LINKEDIN_EMAIL=your-email@example.com
LINKEDIN_PASSWORD=your-password

# OR use session cookie (more secure)
LINKEDIN_SESSION_COOKIE=your-li_at-cookie-value
```

### Optional Environment Variables

```bash
# Browser Settings
LINKEDIN_HEADLESS=true          # Run headless (default: true)
LINKEDIN_TIMEOUT=30             # Page load timeout in seconds
```

### Getting LinkedIn Session Cookie

1. Log in to LinkedIn in your browser
2. Open Developer Tools (F12)
3. Go to Application > Cookies > https://www.linkedin.com
4. Find the `li_at` cookie
5. Copy the value
6. Use as `LINKEDIN_SESSION_COOKIE` in .env

**Session cookies are more secure than passwords and less likely to trigger security alerts.**

## API Methods

### post_to_linkedin(payload)

Post content to LinkedIn feed.

**Payload:**
```json
{
  "post_text": "Your post content here",
  "image_path": "/path/to/image.png",
  "hashtags": ["#Sales", "#Growth", "#B2B"]
}
```

**Required Fields:**
- `post_text`: Main post content (max 3000 characters)

**Optional Fields:**
- `image_path`: Path to image file to attach
- `hashtags`: List of hashtags (will be appended to post)

**Response:**
```json
{
  "success": true,
  "post_id": "LINKEDIN-POST-1234567890",
  "timestamp": "2026-03-03T12:34:56",
  "url": "https://www.linkedin.com/feed/update/...",
  "message": "LinkedIn post created successfully"
}
```

### health_check()

Check browser and server health.

**Response:**
```json
{
  "healthy": true,
  "playwright_installed": true,
  "linkedin_configured": true,
  "message": "LinkedIn MCP server ready"
}
```

## Usage Example

```python
from mcp_servers.linkedin_mcp.server import LinkedInMCPServer

# Initialize server
server = LinkedInMCPServer()

# Check health
health = server.health_check()
if not health['healthy']:
    print(f"Server not ready: {health['message']}")
    exit(1)

# Post to LinkedIn
payload = {
    'post_text': 'Excited to announce our Q1 results! 23% YoY growth. #Sales #B2B',
    'hashtags': ['#Growth', '#Innovation']
}

result = server.post_to_linkedin(payload)

if result['success']:
    print(f"✅ Posted: {result['url']}")
else:
    print(f"❌ Failed: {result['error']}")
```

## HITL Workflow

LinkedIn posts MUST go through HITL approval:

```
1. Claude creates approval request in Pending_Approval/
2. Human reviews the post content
3. Human approves by moving to Approved/
4. Approval Executor calls LinkedInMCPServer
5. Post published to LinkedIn
6. Audit log created
```

## Content Guidelines

### What to Post

✅ **Appropriate:**
- Company news and announcements
- Industry insights and thought leadership
- Product updates and launches
- Event announcements
- Employee achievements
- Curated industry content
- Professional tips and advice

❌ **Avoid:**
- Personal matters (unless personal profile)
- Controversial topics
- Political or religious content
- Spam or excessive self-promotion
- Misleading or false information
- Content that violates LinkedIn's Professional Community Policies

### Best Practices

1. **Keep it professional** – LinkedIn is a professional network
2. **Add value** – Share insights, not just promotion
3. **Use hashtags strategically** – 3-5 relevant hashtags
4. **Include visuals** – Images increase engagement
5. **Post at optimal times** – Weekday mornings/afternoons
6. **Engage with comments** – Reply to comments on your posts
7. **Mix content types** – Text, images, articles, polls

## Troubleshooting

### Playwright Not Installed

**Error:** `Playwright is not installed`

**Solution:**
```bash
pip install playwright
playwright install chromium
```

### Login Failed

**Error:** Login timeout or authentication failed

**Solutions:**
1. Check credentials in .env
2. Try using session cookie instead of password
3. Check if LinkedIn requires 2FA verification
4. Manually log in once to establish session

### Post Text Too Long

**Error:** `Post text too long: 3500 characters (max: 3000)`

**Solution:**
- Shorten post text to under 3000 characters
- Move additional content to article or comment
- Use concise language

### Image Upload Failed

**Error:** `Could not find file input for image attachment`

**Solution:**
1. Check image file exists at specified path
2. Ensure image is in supported format (PNG, JPG, etc.)
3. Try without image first to isolate issue

### Account Restricted

**Warning:** If your LinkedIn account is restricted

**Solutions:**
1. **Stop using automation immediately**
2. Contact LinkedIn support
3. Review LinkedIn's Terms of Service
4. Consider using official API instead

## Security Considerations

### Credential Storage

- ✅ Store in environment variables (.env file)
- ✅ Never commit .env to version control
- ✅ Add .env to .gitignore
- ✅ Use session cookies when possible
- ❌ Never hardcode credentials in code

### Account Safety

- ✅ Use HITL approval for every post
- ✅ Review post content before publishing
- ✅ Monitor LinkedIn account for unusual activity
- ✅ Use 2-factor authentication on LinkedIn
- ✅ Consider dedicated account for automation

### Rate Limiting

- ✅ Space out posts (at least 1 hour apart)
- ✅ Limit to 3-5 posts per day maximum
- ✅ Monitor for rate limit warnings
- ❌ Don't post spam or low-quality content

## Audit & Compliance

All LinkedIn posts are logged to:
- `memory/Logs/YYYY-MM-DD.jsonl` – Audit trail
- `memory/Done/` – Execution results

This provides:
- Complete record of all posts
- Timestamp of each post
- Success/failure status
- Post URLs for reference

---

*LinkedIn MCP Server – Silver Tier*
*Version 1.0.0*
*⚠️ Use responsibly and at your own risk*
