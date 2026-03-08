#!/usr/bin/env python3
"""
LinkedIn MCP Server Configuration

Loads LinkedIn configuration from environment variables.

⚠️ SECURITY WARNING:
- LinkedIn credentials are sensitive
- Never commit credentials to version control
- Use environment variables only
- Consider using LinkedIn API instead of automation for production
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional


class LinkedInConfig:
    """
    LinkedIn configuration loaded from environment variables.

    Required Environment Variables:
        - LINKEDIN_EMAIL: LinkedIn account email
        - LINKEDIN_PASSWORD: LinkedIn account password

    Optional Environment Variables:
        - LINKEDIN_SESSION_COOKIE: LinkedIn session cookie (alternative to password)
        - LINKEDIN_HEADLESS: Run headless (default: true)
        - LINKEDIN_TIMEOUT: Page load timeout in seconds (default: 30)

    ⚠️ IMPORTANT: LinkedIn Automation Warning
    Automated posting to LinkedIn may violate their Terms of Service.
    Consider these alternatives:
    - Use LinkedIn Marketing API
    - Use LinkedIn Developer Platform
    - Use official social media management tools
    """

    def __init__(self):
        """Load configuration from environment variables."""
        # Check for DRY_RUN mode (skip validation)
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'

        # LinkedIn credentials
        self.linkedin_email = os.getenv('LINKEDIN_EMAIL')
        self.linkedin_password = os.getenv('LINKEDIN_PASSWORD')
        self.linkedin_session_cookie = os.getenv('LINKEDIN_SESSION_COOKIE')

        # Browser settings
        self.headless = os.getenv('LINKEDIN_HEADLESS', 'true').lower() == 'true'
        self.timeout = int(os.getenv('LINKEDIN_TIMEOUT', '30'))

        # Validate (skip in DRY_RUN mode)
        if not self.dry_run:
            self._validate()

    def _validate(self):
        """Validate that required configuration is present."""
        # Need either password OR session cookie
        if not self.linkedin_email:
            raise ValueError(
                "Missing LINKEDIN_EMAIL in environment variables"
            )

        if not self.linkedin_password and not self.linkedin_session_cookie:
            raise ValueError(
                "Missing LINKEDIN_PASSWORD or LINKEDIN_SESSION_COOKIE in environment variables"
            )

    def is_configured(self) -> bool:
        """Check if LinkedIn is properly configured."""
        try:
            self._validate()
            return True
        except ValueError:
            return False

    def get_config(self) -> Dict[str, Any]:
        """Get LinkedIn configuration dictionary."""
        return {
            'email': self.linkedin_email,
            'headless': self.headless,
            'timeout': self.timeout
        }

    def get_masked_config(self) -> Dict[str, str]:
        """Get configuration with sensitive data masked."""
        return {
            'email': self._mask_email(self.linkedin_email),
            'password': '***MASKED***' if self.linkedin_password else 'Not used',
            'session_cookie': '***MASKED***' if self.linkedin_session_cookie else 'Not used',
            'headless': str(self.headless),
            'timeout': str(self.timeout)
        }

    def _mask_email(self, email: Optional[str]) -> str:
        """Mask email address for logging."""
        if not email:
            return 'not-configured'

        parts = email.split('@')
        if len(parts) != 2:
            return '***@***'

        username, domain = parts
        if len(username) <= 3:
            masked_username = '***'
        else:
            masked_username = username[:3] + '***'

        return f"{masked_username}@{domain}"


def get_linkedin_config() -> LinkedInConfig:
    """Get singleton LinkedInConfig instance."""
    return LinkedInConfig()


if __name__ == "__main__":
    print("LinkedIn MCP Server – Configuration Test")
    print("=" * 70)
    print()

    try:
        config = LinkedInConfig()

        print("✅ Configuration loaded successfully")
        print()
        print("Configuration (masked for security):")
        for key, value in config.get_masked_config().items():
            print(f"  {key}: {value}")
        print()
        print(f"  Fully configured: {config.is_configured()}")
        print()
        print("⚠️ WARNING:")
        print("  Automated posting to LinkedIn may violate their Terms of Service.")
        print("  Consider using LinkedIn Marketing API for production use.")
        print("  This should only be used for legitimate business purposes.")

    except ValueError as e:
        print(f"❌ Configuration error: {e}")
        print()
        print("To fix:")
        print("  1. Copy .env.example to .env")
        print("  2. Add your LinkedIn credentials:")
        print("     LINKEDIN_EMAIL=your-email@example.com")
        print("     LINKEDIN_PASSWORD=your-password")
        print("  Or use session cookie:")
        print("     LINKEDIN_SESSION_COOKIE=your-cookie-value")
        sys.exit(1)
