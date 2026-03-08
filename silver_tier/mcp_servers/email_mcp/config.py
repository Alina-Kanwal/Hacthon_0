#!/usr/bin/env python3
"""
Email MCP Server Configuration

Loads email configuration from environment variables.
Never stores credentials in code or configuration files.
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional


class EmailConfig:
    """
    Email configuration loaded from environment variables.

    Required Environment Variables:
        - SMTP_HOST: SMTP server hostname (e.g., smtp.gmail.com)
        - SMTP_PORT: SMTP port (e.g., 587 for TLS)
        - SMTP_USER: Email address for authentication
        - SMTP_PASS: App password or email password

    Optional Environment Variables:
        - SMTP_USE_TLS: Use TLS encryption (default: true)
        - SMTP_FROM: Default from address (default: SMTP_USER)
        - SMTP_FROM_NAME: Default from name (default: "Digital FTE")
    """

    def __init__(self):
        """Load configuration from environment variables."""
        # Check for DRY_RUN mode (skip validation)
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'

        # SMTP Configuration
        self.smtp_host = os.getenv('SMTP_HOST')
        self.smtp_port = self._get_int_env('SMTP_PORT', 587)
        self.smtp_user = os.getenv('SMTP_USER')
        self.smtp_pass = os.getenv('SMTP_PASS')
        self.smtp_use_tls = os.getenv('SMTP_USE_TLS', 'true').lower() == 'true'

        # Default From Configuration
        self.smtp_from = os.getenv('SMTP_FROM', self.smtp_user)
        self.smtp_from_name = os.getenv('SMTP_FROM_NAME', 'Digital FTE')

        # Validate required fields (skip in DRY_RUN mode)
        if not self.dry_run:
            self._validate()

    def _get_int_env(self, key: str, default: int) -> int:
        """Get integer environment variable with default."""
        try:
            return int(os.getenv(key, str(default)))
        except ValueError:
            return default

    def _validate(self):
        """Validate that required configuration is present."""
        missing = []

        if not self.smtp_host:
            missing.append('SMTP_HOST')
        if not self.smtp_user:
            missing.append('SMTP_USER')
        if not self.smtp_pass:
            missing.append('SMTP_PASS')

        if missing:
            raise ValueError(
                f"Missing required email configuration: {', '.join(missing)}\n"
                f"Please set these environment variables or add them to .env file"
            )

    def is_configured(self) -> bool:
        """Check if email is properly configured."""
        try:
            self._validate()
            return True
        except ValueError:
            return False

    def get_smtp_config(self) -> Dict[str, Any]:
        """
        Get SMTP configuration dictionary.

        Returns:
            Dictionary with SMTP connection parameters
        """
        return {
            'host': self.smtp_host,
            'port': self.smtp_port,
            'username': self.smtp_user,
            'password': self.smtp_pass,
            'use_tls': self.smtp_use_tls,
            'from_address': self.smtp_from,
            'from_name': self.smtp_from_name
        }

    def get_masked_config(self) -> Dict[str, str]:
        """
        Get configuration with sensitive data masked.

        Useful for logging and debugging.
        """
        return {
            'smtp_host': self.smtp_host,
            'smtp_port': str(self.smtp_port),
            'smtp_user': self._mask_email(self.smtp_user),
            'smtp_pass': '***MASKED***',
            'smtp_from': self._mask_email(self.smtp_from),
            'smtp_from_name': self.smtp_from_name,
            'use_tls': str(self.smtp_use_tls)
        }

    def _mask_email(self, email: Optional[str]) -> str:
        """Mask email address for logging."""
        if not email:
            return 'not-configured'

        # Show first 3 chars and domain
        parts = email.split('@')
        if len(parts) != 2:
            return '***@***'

        username, domain = parts
        if len(username) <= 3:
            masked_username = '***'
        else:
            masked_username = username[:3] + '***'

        return f"{masked_username}@{domain}"


# Singleton instance
_config_instance: Optional[EmailConfig] = None


def get_email_config() -> EmailConfig:
    """
    Get singleton EmailConfig instance.

    Returns:
        EmailConfig instance
    """
    global _config_instance

    if _config_instance is None:
        _config_instance = EmailConfig()

    return _config_instance


# ============================================================================
# TEST CONFIGURATION
# ============================================================================
if __name__ == "__main__":
    import sys

    print("Email MCP Server – Configuration Test")
    print("=" * 70)
    print()

    try:
        config = EmailConfig()

        print("✅ Configuration loaded successfully")
        print()
        print("Configuration (masked for security):")
        for key, value in config.get_masked_config().items():
            print(f"  {key}: {value}")
        print()
        print(f"  Fully configured: {config.is_configured()}")

    except ValueError as e:
        print(f"❌ Configuration error: {e}")
        print()
        print("To fix:")
        print("  1. Copy .env.example to .env")
        print("  2. Add your SMTP credentials:")
        print("     SMTP_HOST=smtp.gmail.com")
        print("     SMTP_PORT=587")
        print("     SMTP_USER=your-email@gmail.com")
        print("     SMTP_PASS=your-app-password")
        sys.exit(1)
