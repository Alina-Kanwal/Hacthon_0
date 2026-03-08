# Email MCP Server – Documentation

## Overview

The Email MCP Server provides a secure interface for sending emails via SMTP after HITL (Human-in-the-Loop) approval.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    EMAIL SENDING FLOW                      │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. Claude needs to send email                              │
│     │                                                        │
│     ├─► Create approval request in Pending_Approval/         │
│     └─► STOP – wait for human approval                      │
│                                                              │
│  2. Human reviews & approves                                │
│     │                                                        │
│     └─► Move folder to Approved/                             │
│                                                              │
│  3. Approval Executor detects approved folder               │
│     │                                                        │
│     ├─► Read action_payload.json                            │
│     ├─► Call EmailMCPServer.send_email()                    │
│     └─► Log result to audit log                             │
│                                                              │
│  4. Email sent via SMTP                                     │
│     │                                                        │
│     └─► Move folder to Done/ with execution results          │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Configuration

### Required Environment Variables

```bash
# SMTP Server Configuration
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASS=your-app-password

# Optional Configuration
SMTP_USE_TLS=true
SMTP_FROM=your-email@gmail.com
SMTP_FROM_NAME=Digital FTE
```

### For Gmail

1. Enable 2-Factor Authentication on your Google Account
2. Generate an App Password: https://myaccount.google.com/apppasswords
3. Use the App Password (16 characters) as `SMTP_PASS`

### For Other Providers

- **Outlook/Office365**: smtp.office365.com:587
- **Yahoo**: smtp.mail.yahoo.com:587
- **SendGrid**: smtp.sendgrid.net:587

## API Methods

### send_email(payload)

Send an email via SMTP.

**Payload:**
```json
{
  "to": "recipient@example.com",
  "cc": ["cc1@example.com", "cc2@example.com"],
  "bcc": ["bcc@example.com"],
  "subject": "Email Subject",
  "body": "Email body content",
  "body_type": "plain",
  "attachments": ["/path/to/file.pdf"],
  "reply_to": "reply-to@example.com",
  "from_name": "Custom From Name"
}
```

**Required Fields:**
- `to`: Recipient email address
- `subject`: Email subject
- `body`: Email body content

**Optional Fields:**
- `cc`: CC recipients (list)
- `bcc`: BCC recipients (list)
- `body_type`: 'plain' or 'html' (default: 'plain')
- `attachments`: List of file paths
- `reply_to`: Reply-to address
- `from_name`: From name override

**Response:**
```json
{
  "success": true,
  "email_id": "EMAIL-1234567890",
  "timestamp": "2026-03-03T12:34:56",
  "recipients": ["recipient@example.com"],
  "subject": "Email Subject",
  "from_address": "sender@example.com",
  "message": "Email sent successfully"
}
```

### health_check()

Check SMTP connection health.

**Response:**
```json
{
  "healthy": true,
  "message": "SMTP connection successful",
  "smtp_host": "smtp.gmail.com",
  "smtp_port": 587,
  "from_address": "sender@example.com"
}
```

## Usage Example

```python
from mcp_servers.email_mcp.server import EmailMCPServer

# Initialize server
server = EmailMCPServer()

# Check health
health = server.health_check()
if not health['healthy']:
    print(f"SMTP not ready: {health['message']}")
    exit(1)

# Send email
payload = {
    'to': 'recipient@example.com',
    'subject': 'Test Email',
    'body': 'This is a test email from the Digital FTE.',
    'body_type': 'plain'
}

result = server.send_email(payload)

if result['success']:
    print(f"✅ Email sent: {result['email_id']}")
else:
    print(f"❌ Failed: {result['error']}")
```

## Security

- ✅ Credentials stored in environment variables only
- ✅ Never logged or written to files
- ✅ All emails require HITL approval
- ✅ Audit logging for all email sends
- ✅ Input validation on all fields

## Testing

```bash
# Test configuration
python mcp-servers/email-mcp/config.py

# Test server
python mcp-servers/email-mcp/server.py

# Test full workflow (requires orchestrator)
python orchestrator/approval_executor.py
```

## Troubleshooting

### SMTP Authentication Failed

**Error:** `SMTP authentication failed`

**Solution:**
1. Verify SMTP_USER and SMTP_PASS in .env
2. For Gmail: Use App Password, not regular password
3. Enable 2-Factor Authentication on Google Account

### Attachment Not Found

**Error:** `Attachment not found: /path/to/file.pdf`

**Solution:**
1. Verify attachment path is correct
2. Use absolute paths or paths relative to project root
3. Ensure file exists and is readable

### Invalid Email Address

**Error:** `Invalid recipient email address: xxx`

**Solution:**
1. Verify email address format
2. Ensure no typos in address
3. Check for extra spaces or special characters

---

*Email MCP Server – Silver Tier*
*Version 1.0.0*
