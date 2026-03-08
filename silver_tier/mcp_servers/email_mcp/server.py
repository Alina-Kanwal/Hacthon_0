#!/usr/bin/env python3
"""
Email MCP Server – Silver Tier

Model Context Protocol (MCP) server for sending emails via SMTP.

This server implements a simple MCP interface for email operations:
- send_email: Send an email via SMTP

All operations require HITL approval before execution.
"""

import os
import sys
import smtplib
import json
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from .config import EmailConfig   # dot (.) add karo → same folder se import


class EmailMCPServer:
    """
    Email MCP Server – sends emails via SMTP after HITL approval.

    Methods:
    - send_email(payload): Send email with validation and logging
    - validate_payload(payload): Validate email data before sending
    - health_check(): Check SMTP connection
    """

    def __init__(self):
        """Initialize the email MCP server."""
        # Check for DRY_RUN mode
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'

        self.config = EmailConfig()
        self.smtp_config = self.config.get_smtp_config()

    def send_email(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Send an email via SMTP.

        Args:
            payload: Dictionary containing:
                - to: Recipient email (required)
                - cc: CC recipients (optional, list)
                - bcc: BCC recipients (optional, list)
                - subject: Email subject (required)
                - body: Email body (required)
                - body_type: 'html' or 'plain' (default: 'plain')
                - attachments: List of attachment paths (optional)
                - reply_to: Reply-to address (optional)
                - from_name: From name override (optional)

        Returns:
            Dictionary with:
                - success: True/False
                - message: Status message
                - email_id: Unique email ID
                - timestamp: Send timestamp
                - recipients: List of recipients
                - error: Error details (if failed)
        """
        email_id = f"EMAIL-{int(time.time())}"
        timestamp = datetime.now().isoformat()

        # DRY_RUN mode - just log, don't actually send
        if self.dry_run:
            return {
                'success': True,
                'email_id': email_id,
                'timestamp': timestamp,
                'message': f'[DRY-RUN] Would send email to {payload.get("to", "unknown")}',
                'recipients': [payload.get('to', '')],
                'dry_run': True
            }

        try:
            # Validate payload
            validation_result = self.validate_payload(payload)
            if not validation_result['valid']:
                return {
                    'success': False,
                    'email_id': email_id,
                    'timestamp': timestamp,
                    'error': validation_result['error']
                }

            # Extract email parameters
            to_address = payload['to']
            cc_addresses = payload.get('cc', [])
            bcc_addresses = payload.get('bcc', [])
            subject = payload['subject']
            body = payload['body']
            body_type = payload.get('body_type', 'plain')
            attachments = payload.get('attachments', [])
            reply_to = payload.get('reply_to', self.smtp_config['from_address'])
            from_name = payload.get('from_name', self.smtp_config['from_name'])

            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = f"{from_name} <{self.smtp_config['from_address']}>"
            msg['To'] = to_address
            msg['Reply-To'] = reply_to

            if cc_addresses:
                msg['Cc'] = ', '.join(cc_addresses)

            # Add body
            if body_type == 'html':
                msg.attach(MIMEText(body, 'html'))
            else:
                msg.attach(MIMEText(body, 'plain'))

            # Add attachments
            for attachment_path in attachments:
                self._add_attachment(msg, attachment_path)

            # All recipients (for SMTP send)
            all_recipients = [to_address] + cc_addresses + bcc_addresses

            # Send via SMTP
            with smtplib.SMTP(
                self.smtp_config['host'],
                self.smtp_config['port'],
                timeout=30
            ) as server:
                if self.smtp_config['use_tls']:
                    server.starttls()

                server.login(
                    self.smtp_config['username'],
                    self.smtp_config['password']
                )

                server.send_message(msg, to_addrs=all_recipients)

            # Success response
            return {
                'success': True,
                'email_id': email_id,
                'timestamp': timestamp,
                'recipients': all_recipients,
                'subject': subject,
                'from_address': self.smtp_config['from_address'],
                'message': 'Email sent successfully'
            }

        except smtplib.SMTPAuthenticationError as e:
            return {
                'success': False,
                'email_id': email_id,
                'timestamp': timestamp,
                'error': f'SMTP authentication failed: {str(e)}',
                'hint': 'Check SMTP_USER and SMTP_PASS in .env file'
            }

        except smtplib.SMTPException as e:
            return {
                'success': False,
                'email_id': email_id,
                'timestamp': timestamp,
                'error': f'SMTP error: {str(e)}'
            }

        except Exception as e:
            return {
                'success': False,
                'email_id': email_id,
                'timestamp': timestamp,
                'error': f'Unexpected error: {str(e)}'
            }

    def validate_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate email payload before sending.

        Args:
            payload: Email payload dictionary

        Returns:
            Dictionary with:
                - valid: True/False
                - error: Error message (if invalid)
        """
        required_fields = ['to', 'subject', 'body']

        for field in required_fields:
            if field not in payload or not payload[field]:
                return {
                    'valid': False,
                    'error': f'Missing required field: {field}'
                }

        # Validate email addresses
        to_address = payload['to']

        if not self._is_valid_email(to_address):
            return {
                'valid': False,
                'error': f'Invalid recipient email address: {to_address}'
            }

        # Validate CC if present
        if 'cc' in payload:
            for cc_address in payload['cc']:
                if not self._is_valid_email(cc_address):
                    return {
                        'valid': False,
                        'error': f'Invalid CC email address: {cc_address}'
                    }

        # Validate attachments if present
        if 'attachments' in payload:
            for attachment_path in payload['attachments']:
                path = Path(attachment_path)
                if not path.exists():
                    return {
                        'valid': False,
                        'error': f'Attachment not found: {attachment_path}'
                    }

        return {'valid': True}

    def _is_valid_email(self, email: str) -> bool:
        """Basic email validation."""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))

    def _add_attachment(self, msg: MIMEMultipart, attachment_path: str):
        """Add attachment to email message."""
        path = Path(attachment_path)

        if not path.exists():
            raise FileNotFoundError(f'Attachment not found: {attachment_path}')

        # Read file
        with open(path, 'rb') as f:
            part = MIMEApplication(f.read())

        # Set headers
        part.add_header(
            'Content-Disposition',
            'attachment',
            filename=path.name
        )

        msg.attach(part)

    def health_check(self) -> Dict[str, Any]:
        """
        Check SMTP connection health.

        Returns:
            Dictionary with health status
        """
        try:
            with smtplib.SMTP(
                self.smtp_config['host'],
                self.smtp_config['port'],
                timeout=10
            ) as server:
                if self.smtp_config['use_tls']:
                    server.starttls()

                server.login(
                    self.smtp_config['username'],
                    self.smtp_config['password']
                )

                return {
                    'healthy': True,
                    'message': 'SMTP connection successful',
                    'smtp_host': self.smtp_config['host'],
                    'smtp_port': self.smtp_config['port'],
                    'from_address': self.smtp_config['from_address']
                }

        except Exception as e:
            return {
                'healthy': False,
                'message': f'SMTP connection failed: {str(e)}'
            }


# ============================================================================
# MCP SERVER INTERFACE (JSON-RPC style)
# ============================================================================
def handle_mcp_request(request: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle MCP server request.

    Args:
        request: Dictionary with:
            - method: 'send_email' or 'health_check'
            - params: Method parameters

    Returns:
        Response dictionary
    """
    server = EmailMCPServer()

    method = request.get('method')
    params = request.get('params', {})

    if method == 'send_email':
        return server.send_email(params)

    elif method == 'health_check':
        return server.health_check()

    else:
        return {
            'error': f'Unknown method: {method}',
            'available_methods': ['send_email', 'health_check']
        }


# ============================================================================
# FOR TESTING: Run server directly
# ============================================================================
if __name__ == "__main__":
    import sys

    print("Email MCP Server – Test Mode")
    print("=" * 70)
    print()

    # Test configuration
    print("[1/3] Testing configuration...")
    try:
        server = EmailMCPServer()
        print("✅ Configuration loaded")
        print(f"   SMTP: {server.smtp_config['host']}:{server.smtp_config['port']}")
        print(f"   From: {server.config._mask_email(server.smtp_config['from_address'])}")
    except Exception as e:
        print(f"❌ Configuration failed: {e}")
        sys.exit(1)

    # Test health check
    print()
    print("[2/3] Testing SMTP connection...")
    health = server.health_check()
    if health['healthy']:
        print("✅ SMTP connection successful")
    else:
        print(f"❌ SMTP connection failed: {health['message']}")
        sys.exit(1)

    # Test email validation
    print()
    print("[3/3] Testing email validation...")
    test_payload = {
        'to': 'test@example.com',
        'subject': 'Test Email',
        'body': 'This is a test email.'
    }

    validation = server.validate_payload(test_payload)
    if validation['valid']:
        print("✅ Email validation working")
    else:
        print(f"❌ Email validation failed: {validation['error']}")

    print()
    print("=" * 70)
    print("Email MCP Server is ready!")
    print()
    print("Usage:")
    print("  from mcp_servers.email_mcp.server import EmailMCPServer")
    print("  server = EmailMCPServer()")
    print("  result = server.send_email(payload)")
    print()
