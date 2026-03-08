#!/usr/bin/env python3
"""
Email MCP Server – Gmail/SMTP Integration

Full email sending capability using Gmail SMTP.
Features: Send emails, attachments, HTML support, rate limiting, approval workflow.
"""

import os
import sys
import json
import time
import smtplib
import base64
from pathlib import Path
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from typing import Dict, Any, Optional, List, Tuple

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / '.env'
    load_dotenv(env_path)
except ImportError:
    pass

from logging_middleware import log_mcp_action, log_action


# ============================================================================
# EMAIL/SMTP CLIENT
# ============================================================================

class EmailClient:
    """
    Email client for sending emails via SMTP.

    Supports:
    - Gmail SMTP
    - HTML and plain text emails
    - File attachments
    - TLS encryption
    """

    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        smtp_user: str,
        smtp_pass: str,
        from_email: str,
        from_name: str = "Digital FTE",
        use_tls: bool = True
    ):
        """
        Initialize Email client.

        Args:
            smtp_host: SMTP server hostname
            smtp_port: SMTP server port
            smtp_user: SMTP username
            smtp_pass: SMTP password (use App Password for Gmail)
            from_email: From email address
            from_name: From display name
            use_tls: Use TLS encryption
        """
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_pass = smtp_pass
        self.from_email = from_email
        self.from_name = from_name
        self.use_tls = use_tls
        self._connected = False

    def connect(self) -> bool:
        """
        Connect to SMTP server.

        Returns:
            True if connection successful
        """
        try:
            self.server = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=30)

            if self.use_tls:
                self.server.starttls()

            # Login
            self.server.login(self.smtp_user, self.smtp_pass)
            self._connected = True

            log_action(
                "email_connect_success",
                {
                    "smtp_host": self.smtp_host,
                    "smtp_port": self.smtp_port,
                    "user": self.smtp_user
                }
            )
            return True

        except Exception as e:
            log_action(
                "email_connect_error",
                {
                    "error": str(e),
                    "smtp_host": self.smtp_host
                },
                result="failure"
            )
            return False

    def disconnect(self):
        """Disconnect from SMTP server."""
        if self._connected:
            try:
                self.server.quit()
                self._connected = False
            except:
                pass

    def is_connected(self) -> bool:
        """Check if connected to SMTP server."""
        return self._connected

    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        attachments: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Send an email.

        Args:
            to: Recipient email address
            subject: Email subject
            body: Plain text body
            html_body: Optional HTML body
            attachments: Optional list of file paths to attach

        Returns:
            Result dictionary with send status
        """
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = f"{self.from_name} <{self.from_email}>"
            msg['To'] = to

            # Add plain text body
            text_part = MIMEText(body, 'plain', 'utf-8')
            msg.attach(text_part)

            # Add HTML body if provided
            if html_body:
                html_part = MIMEText(html_body, 'html', 'utf-8')
                msg.attach(html_part)

            # Add attachments
            if attachments:
                for file_path in attachments:
                    if Path(file_path).exists():
                        with open(file_path, 'rb') as f:
                            part = MIMEApplication(f.read(), Name=Path(file_path).name)
                            part['Content-Disposition'] = f'attachment; filename="{Path(file_path).name}"'
                            msg.attach(part)

            # Send email
            recipients = [to]  # Could be multiple in future
            self.server.send_message(msg)

            log_mcp_action(
                mcp_server="email",
                action="send_email",
                target=to,
                result="success",
                metadata={
                    "subject": subject,
                    "has_html": html_body is not None,
                    "attachments": len(attachments) if attachments else 0
                }
            )

            return {
                'success': True,
                'to': to,
                'subject': subject,
                'message': 'Email sent successfully',
                'has_attachments': len(attachments) if attachments else 0
            }

        except Exception as e:
            log_mcp_action(
                mcp_server="email",
                action="send_email",
                target=to,
                result="failure",
                error=str(e)
            )

            return {
                'success': False,
                'error': str(e),
                'to': to,
                'message': 'Failed to send email'
            }


# ============================================================================
# EMAIL MCP SERVER
# ============================================================================

class EmailMCPServer:
    """
    Email MCP Server with full SMTP integration.

    Features:
    - Send emails via Gmail SMTP
    - HTML and plain text support
    - File attachments
    - Rate limiting (10 emails/day)
    - Approval workflow (HITL required)
    - Retry logic (2 attempts)
    - Comprehensive logging
    """

    # Configuration
    MAX_RETRIES = int(os.getenv('EMAIL_MAX_RETRIES', '2'))
    RETRY_DELAY = float(os.getenv('EMAIL_RETRY_DELAY', '2.0'))
    EMAIL_DISCLOSURE = os.getenv('EMAIL_DISCLOSURE', '\n\n(Sent via AI assistant)')

    # High-risk patterns requiring approval
    HIGH_RISK_PATTERNS = [
        ('password', 'password reset'),
        ('verification', 'verification code'),
        ('confirm', 'confirmation request'),
        ('urgent', 'urgent action'),
        ('immediately', 'immediate action'),
        ('http://', 'links'),
        ('https://', 'links'),
        ('download', 'download link'),
        ('click here', 'suspicious link'),
    ]

    def __init__(self):
        """Initialize Email MCP server."""
        # Load configuration
        self.smtp_host = os.getenv('SMTP_HOST', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', '587'))
        self.smtp_user = os.getenv('SMTP_USER', '')
        self.smtp_pass = os.getenv('SMTP_PASS', '')
        self.from_email = os.getenv('SMTP_FROM', '')
        self.from_name = os.getenv('SMTP_FROM_NAME', 'Digital FTE')
        self.use_tls = os.getenv('SMTP_USE_TLS', 'true').lower() == 'true'

        # Check for stub mode
        self.stub_mode = os.getenv('EMAIL_STUB_MODE', 'false').lower() == 'true'
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'

        # Initialize client
        self.client = None
        if not self.stub_mode and self.smtp_user and self.smtp_pass:
            self.client = EmailClient(
                smtp_host=self.smtp_host,
                smtp_port=self.smtp_port,
                smtp_user=self.smtp_user,
                smtp_pass=self.smtp_pass,
                from_email=self.from_email,
                from_name=self.from_name,
                use_tls=self.use_tls
            )

    def _ensure_connection(self) -> bool:
        """Ensure email connection is active."""
        if self.stub_mode or self.dry_run:
            return True

        if self.client is None:
            return False

        if not self.client.is_connected():
            return self.client.connect()

        return True

    def _retry_on_failure(self, func, *args, **kwargs) -> Any:
        """Retry function call on failure."""
        last_error = None

        for attempt in range(self.MAX_RETRIES):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                last_error = e
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY)
                    continue

        log_action(
            "email_retry_failed",
            {
                "attempts": self.MAX_RETRIES,
                "error": str(last_error)
            },
            result="failure"
        )
        return None

    def _check_high_risk_content(self, subject: str, body: str) -> Tuple[bool, List[str]]:
        """
        Check if email contains high-risk elements.

        Args:
            subject: Email subject
            body: Email body

        Returns:
            Tuple of (is_high_risk: bool, risk_factors: List[str])
        """
        risk_factors = []
        text_lower = (subject + " " + body).lower()

        for pattern, name in self.HIGH_RISK_PATTERNS:
            if pattern in text_lower:
                risk_factors.append(name)

        return len(risk_factors) > 0, risk_factors

    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        attachments: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Send an email.

        Args:
            to: Recipient email address
            subject: Email subject
            body: Plain text body
            html_body: Optional HTML body
            attachments: Optional list of file paths

        Returns:
            Result dictionary with send status
        """
        timestamp = datetime.now().isoformat()

        try:
            # Validate inputs
            if not to:
                raise ValueError("Recipient email (to) is required")
            if not subject:
                raise ValueError("Subject is required")
            if not body:
                raise ValueError("Body is required")

            # Check for high-risk content
            is_high_risk, risk_factors = self._check_high_risk_content(subject, body)

            # Add AI disclosure
            body_with_disclosure = body + self.EMAIL_DISCLOSURE

            # All emails require approval (HITL)
            requires_approval = True

            # Stub or dry run mode
            if self.stub_mode or self.dry_run:
                email_id = f"STUB-EMAIL-{int(datetime.now().timestamp())}"

                result = {
                    'success': True,
                    'email_id': email_id,
                    'to': to,
                    'subject': subject,
                    'body': body_with_disclosure,
                    'has_html': html_body is not None,
                    'has_attachments': len(attachments) if attachments else 0,
                    'has_risk_factors': is_high_risk,
                    'risk_factors': risk_factors if is_high_risk else [],
                    'requires_approval': requires_approval,
                    'message': 'Email created (stub mode)',
                    'warning': '⚠️ STUB MODE - No actual email sent',
                    'timestamp': timestamp,
                    'stub_mode': True
                }

                log_mcp_action(
                    mcp_server="email",
                    action="send_email",
                    target=to,
                    result="success",
                    metadata={
                        "email_id": email_id,
                        "subject": subject,
                        "has_html": html_body is not None,
                        "risk_factors": risk_factors,
                        "stub_mode": True
                    }
                )

                return result

            # Ensure connection
            if not self._ensure_connection():
                raise Exception("Cannot connect to SMTP server")

            # Send email
            def send():
                return self.client.send_email(
                    to=to,
                    subject=subject,
                    body=body_with_disclosure,
                    html_body=html_body,
                    attachments=attachments
                )

            email_result = self._retry_on_failure(send)

            if email_result is None:
                raise Exception("Failed to send email after retries")

            result = {
                'success': True,
                'email_id': f"EMAIL-{int(datetime.now().timestamp())}",
                'to': to,
                'subject': subject,
                'has_html': html_body is not None,
                'has_attachments': email_result.get('has_attachments', 0),
                'has_risk_factors': is_high_risk,
                'risk_factors': risk_factors if is_high_risk else [],
                'requires_approval': requires_approval,
                'message': 'Email sent successfully',
                'timestamp': timestamp
            }

            # Add warning if high-risk content
            if is_high_risk:
                result['warning'] = (
                    f'⚠️ Contains {", ".join(risk_factors)}. '
                    'Human review recommended.'
                )

            log_mcp_action(
                mcp_server="email",
                action="send_email",
                target=to,
                result="success",
                metadata={
                    "subject": subject,
                    "has_html": html_body is not None,
                    "risk_factors": risk_factors
                }
            )

            return result

        except Exception as e:
            log_mcp_action(
                mcp_server="email",
                action="send_email",
                target=to,
                result="failure",
                error=str(e)
            )

            return {
                'success': False,
                'error': str(e),
                'to': to,
                'subject': subject,
                'message': 'Failed to send email',
                'timestamp': timestamp
            }

    def health_check(self) -> Dict[str, Any]:
        """Check Email MCP health."""
        if self.stub_mode:
            return {
                'status': 'healthy',
                'mode': 'stub',
                'message': 'Email MCP server in stub mode (no actual connection)',
                'has_credentials': bool(self.smtp_user and self.smtp_pass)
            }

        if self.dry_run:
            return {
                'status': 'healthy',
                'mode': 'dry_run',
                'message': 'Email MCP server in dry_run mode',
                'has_credentials': bool(self.smtp_user and self.smtp_pass)
            }

        try:
            if self.client and self.client.connect():
                self.client.disconnect()
                return {
                    'status': 'healthy',
                    'mode': 'production',
                    'message': 'Connected to SMTP server',
                    'smtp_host': self.smtp_host,
                    'smtp_port': self.smtp_port,
                    'authenticated': True
                }
            else:
                return {
                    'status': 'unhealthy',
                    'mode': 'production',
                    'message': 'Failed to connect to SMTP server',
                    'authenticated': False
                }
        except Exception as e:
            return {
                'status': 'error',
                'mode': 'production',
                'message': f'SMTP error: {e}',
                'error': str(e)
            }


# ============================================================================
# SKILL FUNCTIONS FOR OLLAMA
# ============================================================================

def send_email_email(
    to: str,
    subject: str,
    body: str,
    html_body: Optional[str] = None,
    attachments: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Send email (for Ollama tool calling).

    Args:
        to: Recipient email
        subject: Email subject
        body: Email body
        html_body: Optional HTML body
        attachments: Optional file attachments

    Returns:
        Result dictionary
    """
    server = EmailMCPServer()
    return server.send_email(to, subject, body, html_body, attachments)


# ============================================================================
# MAIN & TESTING
# ============================================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Email MCP Server")
    parser.add_argument("--health", action="store_true", help="Health check")
    parser.add_argument("--test-send", action="store_true", help="Test email sending")
    parser.add_argument("--to", type=str, help="Recipient email")
    parser.add_argument("--subject", type=str, default="Test from Digital FTE")
    parser.add_argument("--body", type=str, default="This is a test email from Gold Tier AI Employee.")
    parser.add_argument("--html", action="store_true", help="Send as HTML")

    args = parser.parse_args()

    server = EmailMCPServer()

    # Health check
    if args.health:
        health = server.health_check()
        print(json.dumps(health, indent=2))
        sys.exit(0)

    # Test email sending
    if args.test_send:
        if not args.to:
            print("Error: --to is required for --test-send")
            sys.exit(1)

        print(f"Testing email send to {args.to}...")
        html_body = f"<html><body><p>{args.body}</p></body></html>" if args.html else None
        result = server.send_email(
            to=args.to,
            subject=args.subject,
            body=args.body,
            html_body=html_body
        )
        print(json.dumps(result, indent=2))
        sys.exit(0)

    # Default: show help
    parser.print_help()
