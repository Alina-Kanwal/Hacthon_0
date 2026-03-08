#!/usr/bin/env python3
"""
Rate Limiter – Gold Tier Security & Anti-Abuse

Enforces rate limits on actions to prevent abuse and ensure compliance.
Tracks daily counts in JSON files and validates actions before execution.

Limits:
- Max 10 outgoing emails/day
- Max 3 payments/hour
- Max 5 social posts/day
- Custom limits via configuration

Safety:
- Blacklist patterns from Business_Goals.md
- All payments >$100 → HITL required
- New payees → HITL required
- Forbidden content detection
"""

import os
import sys
import json
import time
from pathlib import Path
from datetime import datetime, date, timedelta
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
import re

# Load environment variables
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / '.env'
    load_dotenv(env_path)
except ImportError:
    pass

from logging_middleware import log_action


@dataclass
class RateLimit:
    """Rate limit configuration for an action type."""
    action_type: str
    max_count: int
    period: str  # 'daily' or 'hourly'
    description: str = ""

    # Current tracking
    current_count: int = 0
    last_reset: Optional[str] = None


class RateLimiter:
    """
    Rate limiter for Digital FTE Gold Tier.

    Tracks action counts and enforces limits to prevent abuse.
    Persists counts to JSON files for recovery across restarts.
    """

    # Default rate limits
    DEFAULT_LIMITS = {
        'email_send': RateLimit(
            action_type='email_send',
            max_count=10,
            period='daily',
            description='Outgoing emails per day'
        ),
        'payment_process': RateLimit(
            action_type='payment_process',
            max_count=3,
            period='hourly',
            description='Payment processing per hour'
        ),
        'social_post': RateLimit(
            action_type='social_post',
            max_count=5,
            period='daily',
            description='Social media posts per day (legacy)'
        ),
        'social_post_fb': RateLimit(
            action_type='social_post_fb',
            max_count=5,
            period='daily',
            description='Facebook posts per day'
        ),
        'social_post_ig': RateLimit(
            action_type='social_post_ig',
            max_count=5,
            period='daily',
            description='Instagram posts per day'
        ),
        'social_post_tw': RateLimit(
            action_type='social_post_tw',
            max_count=5,
            period='daily',
            description='Twitter/X posts per day'
        ),
        'social_post_li': RateLimit(
            action_type='social_post_li',
            max_count=5,
            period='daily',
            description='LinkedIn posts per day'
        ),
        'odoo_invoice': RateLimit(
            action_type='odoo_invoice',
            max_count=20,
            period='daily',
            description='Odoo invoice creations per day'
        ),
    }

    # Forbidden content patterns
    FORBIDDEN_PATTERNS = [
        # Legal/Regulatory
        r'\blawsuit\b',
        r'\blegal action\b',
        r'\bcourt order\b',
        r'\bsubpoena\b',

        # Medical/Health
        r'\bprescription\b.*\bdrug\b',
        r'\bmedical advice\b',
        r'\bdiagnosis\b',
        r'\btreatment\b.*\bcondition\b',

        # Financial高风险
        r'\bwire transfer\b',
        r'\bbank account\b.*\bpassword\b',
        r'\bcredit card\b.*\bcvv\b',
        r'\bsocial security\b.*\bnumber\b',

        # Dangerous/Illegal
        r'\bbomb\b',
        r'\bthreat\b.*\bviolence\b',
        r'\bharass\b',
        r'\bstalk\b',

        # Spam indicators
        r'\bbuy now\b.*\bclick\b',
        r'\b100%\s*\bfree\b',
        r'\bwinner\b.*\bclaim\b',
    ]

    # Blacklist keywords from Business_Goals.md
    BLACKLIST_KEYWORDS = [
        'dating',
        'adult',
        'porn',
        'gambling',
        'betting',
        'crypto exchange',
        'trading platform',
        'get rich quick',
        'multi-level marketing',
        'pyramid scheme',
    ]

    # High-value transaction threshold
    HIGH_VALUE_THRESHOLD = 100  # dollars
    NEW_PAYEE_THRESHOLD = 0  # All new payees need approval

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize rate limiter.

        Args:
            config: Optional configuration dictionary
        """
        # Memory directories
        self.memory_dir = Path(os.getenv('MEMORY_DIR', 'memory'))
        self.logs_dir = self.memory_dir / 'Logs'
        self.business_goals_file = self.memory_dir / 'Business_Goals.md'

        # Ensure directories exist
        self.logs_dir.mkdir(parents=True, exist_ok=True)

        # Load configuration from environment or defaults
        self.limits = self.DEFAULT_LIMITS.copy()

        # Override from environment if specified
        email_limit = os.getenv('MAX_EMAILS_PER_DAY')
        if email_limit:
            self.limits['email_send'].max_count = int(email_limit)

        payment_limit = os.getenv('MAX_PAYMENTS_PER_HOUR')
        if payment_limit:
            self.limits['payment_process'].max_count = int(payment_limit)

        social_limit = os.getenv('MAX_SOCIAL_POSTS_PER_DAY')
        if social_limit:
            self.limits['social_post'].max_count = int(social_limit)

        # High-value thresholds
        self.high_value_threshold = float(
            os.getenv('PAYMENT_HITL_THRESHOLD', str(self.HIGH_VALUE_THRESHOLD))
        )

        # Load blacklist from Business_Goals.md
        self.blacklist_keywords = self.BLACKLIST_KEYWORDS.copy()
        self._load_blacklist_from_goals()

        # Load current counts
        self.counts = self._load_counts()

        # Track rejected actions for analysis
        self.rejected_actions: List[Dict[str, Any]] = []

    def _load_counts(self) -> Dict[str, Dict[str, Any]]:
        """Load current counts from JSON file."""
        counts_file = self.logs_dir / 'daily_counts.json'

        if not counts_file.exists():
            return {}

        try:
            with open(counts_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            log_action(
                "rate_limiter_error",
                {"error": f"Failed to load counts: {e}"},
                result="failure"
            )
            return {}

    def _save_counts(self):
        """Save current counts to JSON file."""
        counts_file = self.logs_dir / 'daily_counts.json'

        try:
            with open(counts_file, 'w', encoding='utf-8') as f:
                json.dump(self.counts, f, indent=2)
        except IOError as e:
            log_action(
                "rate_limiter_error",
                {"error": f"Failed to save counts: {e}"},
                result="failure"
            )

    def _load_blacklist_from_goals(self):
        """Load blacklist keywords from Business_Goals.md."""
        if not self.business_goals_file.exists():
            return

        try:
            content = self.business_goals_file.read_text(encoding='utf-8')

            # Parse subscription blacklist
            subscription_section = re.search(
                r'Subscription Blacklist.*?(?=\n\n|$)',
                content,
                re.DOTCASE | re.MULTILINE
            )

            if subscription_section:
                # Extract keywords
                for line in subscription_section.text.split('\n'):
                    line = line.strip()
                    if line and not line.startswith('#') and '-' in line:
                        # Extract keyword from "- [x] keyword" or "- keyword"
                        keyword = re.sub(r'^[\s\-\*x]+\s*', '', line)
                        keyword = keyword.split('(')[0].strip().lower()
                        if keyword and len(keyword) > 2:
                            self.blacklist_keywords.append(keyword)

        except Exception as e:
            log_action(
                "rate_limiter_warning",
                {"warning": f"Failed to load blacklist: {e}"}
            )

    def _get_today_key(self) -> str:
        """Get today's date key for tracking."""
        return date.today().isoformat()

    def _get_hour_key(self) -> str:
        """Get current hour key for tracking."""
        now = datetime.now()
        return f"{now.date().isoformat()}_{now.hour}"

    def _reset_if_needed(self, rate_limit: RateLimit):
        """Reset count if period has elapsed."""
        today_key = self._get_today_key()

        if rate_limit.period == 'daily':
            last_reset = rate_limit.last_reset
            if last_reset != today_key:
                rate_limit.current_count = 0
                rate_limit.last_reset = today_key

        elif rate_limit.period == 'hourly':
            hour_key = self._get_hour_key()
            last_reset = rate_limit.last_reset
            if last_reset != hour_key:
                rate_limit.current_count = 0
                rate_limit.last_reset = hour_key

    def check_can_do(
        self,
        action_type: str,
        details: Optional[Dict[str, Any]] = None
    ) -> Tuple[bool, str, Optional[str]]:
        """
        Check if an action is allowed under rate limits.

        Args:
            action_type: Type of action to check
            details: Optional additional details for validation

        Returns:
            Tuple of (allowed: bool, reason: str, block_type: Optional[str])
            block_type can be: 'rate_limit', 'forbidden_content', 'high_value', 'new_payee'
        """
        # Get rate limit for this action type
        rate_limit = self.limits.get(action_type)

        if not rate_limit:
            # No rate limit configured, allow
            return True, "No rate limit configured", None

        # Reset count if period elapsed
        self._reset_if_needed(rate_limit)

        # Check rate limit
        if rate_limit.current_count >= rate_limit.max_count:
            reason = (
                f"Rate limit exceeded: {rate_limit.current_count}/{rate_limit.max_count} "
                f"{rate_limit.description} ({rate_limit.period})"
            )
            log_action(
                "rate_limit_exceeded",
                {
                    "action_type": action_type,
                    "current": rate_limit.current_count,
                    "limit": rate_limit.max_count,
                    "period": rate_limit.period
                }
            )
            return False, reason, 'rate_limit'

        # Additional checks for specific action types
        if details:
            # Check for high-value transactions
            if action_type in ['payment_process', 'odoo_invoice']:
                amount = details.get('amount', 0)
                if amount >= self.high_value_threshold:
                    reason = (
                        f"High-value transaction (${amount} >= ${self.high_value_threshold}) "
                        "requires HITL approval"
                    )
                    return False, reason, 'high_value'

                # Check for new payee
                payee = details.get('partner_id', details.get('payee', ''))
                is_new_payee = details.get('new_payee', False)
                if is_new_payee or payee not in self.counts.get('known_payees', {}):
                    reason = (
                        f"New payee '{payee}' requires HITL approval"
                    )
                    return False, reason, 'new_payee'

            # Check for forbidden content
            if action_type in ['email_send', 'social_post']:
                content = details.get('content', '') + details.get('message', '')
                content_lower = content.lower()

                # Check forbidden patterns
                for pattern in self.FORBIDDEN_PATTERNS:
                    if re.search(pattern, content_lower):
                        reason = (
                            f"Forbidden content detected: pattern matched. "
                            "Action rejected for safety reasons."
                        )
                        return False, reason, 'forbidden_content'

                # Check blacklist keywords
                for keyword in self.blacklist_keywords:
                    if keyword in content_lower:
                        reason = (
                            f"Blacklist keyword '{keyword}' detected. "
                            "Action rejected - likely spam or inappropriate."
                        )
                        return False, reason, 'forbidden_content'

        # All checks passed
        return True, "Allowed", None

    def increment(
        self,
        action_type: str,
        details: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Increment the count for an action type.

        Args:
            action_type: Type of action to increment
            details: Optional additional details

        Returns:
            Result dictionary with updated count
        """
        rate_limit = self.limits.get(action_type)

        if not rate_limit:
            return {
                "success": True,
                "action_type": action_type,
                "message": "No rate limit configured"
            }

        # Reset if needed
        self._reset_if_needed(rate_limit)

        # Increment count
        rate_limit.current_count += 1

        # Save counts
        self._save_counts()

        # Track known payees
        if details and action_type in ['payment_process', 'odoo_invoice']:
            payee = details.get('partner_id', details.get('payee', ''))
            if payee:
                if 'known_payees' not in self.counts:
                    self.counts['known_payees'] = {}
                self.counts['known_payees'][payee] = {
                    'first_seen': datetime.now().isoformat(),
                    'transaction_count': self.counts['known_payees'].get(payee, {}).get('transaction_count', 0) + 1
                }

        log_action(
            "rate_limit_increment",
            {
                "action_type": action_type,
                "current_count": rate_limit.current_count,
                "max_count": rate_limit.max_count,
                "remaining": max(0, rate_limit.max_count - rate_limit.current_count)
            }
        )

        return {
            "success": True,
            "action_type": action_type,
            "current_count": rate_limit.current_count,
            "max_count": rate_limit.max_count,
            "remaining": max(0, rate_limit.max_count - rate_limit.current_count),
            "period": rate_limit.period
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get current rate limit statistics."""
        stats = {
            "limits": {},
            "rejected_today": len(self.rejected_actions),
            "blacklist_keywords_count": len(self.blacklist_keywords)
        }

        for action_type, rate_limit in self.limits.items():
            self._reset_if_needed(rate_limit)
            stats["limits"][action_type] = {
                "current": rate_limit.current_count,
                "max": rate_limit.max_count,
                "period": rate_limit.period,
                "remaining": max(0, rate_limit.max_count - rate_limit.current_count),
                "usage_percent": round(
                    (rate_limit.current_count / rate_limit.max_count * 100)
                    if rate_limit.max_count > 0 else 0,
                    1
                )
            }

        return stats

    def check_content_safety(
        self,
        content: str,
        action_type: str
    ) -> Tuple[bool, str]:
        """
        Check content for safety issues.

        Args:
            content: Content to check
            action_type: Type of action (for context)

        Returns:
            Tuple of (safe: bool, reason: str)
        """
        if not content:
            return True, "Empty content"

        content_lower = content.lower()

        # Check forbidden patterns
        for pattern in self.FORBIDDEN_PATTERNS:
            if re.search(pattern, content_lower):
                return False, f"Forbidden pattern detected: {pattern}"

        # Check blacklist keywords
        for keyword in self.blacklist_keywords:
            if keyword in content_lower:
                return False, f"Blacklist keyword detected: {keyword}"

        # Additional checks for specific action types
        if action_type == 'email_send':
            # Check for potential spam
            if re.search(r'\b{3,}buy\b.*\b{3,}click\b', content_lower):
                return False, "Potential spam: excessive urgency and call-to-action"

            # Check for suspicious links
            if re.search(r'http://.*\.(ru|cn|tk|ml)\b', content_lower):
                return False, "Suspicious TLD detected"

            # Check for excessive caps
            caps_ratio = sum(1 for c in content if c.isupper()) / max(len(content), 1)
            if caps_ratio > 0.5:
                return False, "Excessive capitalization (potential spam)"

        return True, "Content passed safety checks"


# Singleton instance
_default_rate_limiter: Optional[RateLimiter] = None


def get_rate_limiter() -> RateLimiter:
    """Get or create default rate limiter instance."""
    global _default_rate_limiter
    if _default_rate_limiter is None:
        _default_rate_limiter = RateLimiter()
    return _default_rate_limiter


# Convenience functions
def check_can_do(
    action_type: str,
    details: Optional[Dict[str, Any]] = None
) -> Tuple[bool, str]:
    """
    Convenience function to check if action is allowed.

    Args:
        action_type: Type of action
        details: Optional details

    Returns:
        Tuple of (allowed: bool, reason: str)
    """
    limiter = get_rate_limiter()
    allowed, reason, block_type = limiter.check_can_do(action_type, details)
    return allowed, reason


def increment(action_type: str, details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Convenience function to increment action count.

    Args:
        action_type: Type of action
        details: Optional details

    Returns:
        Result dictionary
    """
    limiter = get_rate_limiter()
    return limiter.increment(action_type, details)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Rate Limiter - Gold Tier")
    parser.add_argument("--check", help="Check if action is allowed")
    parser.add_argument("--action-type", help="Action type to check")
    parser.add_argument("--stats", action="store_true", help="Show statistics")
    parser.add_argument("--reset", action="store_true", help="Reset daily counts")

    args = parser.parse_args()

    limiter = RateLimiter()

    if args.stats:
        stats = limiter.get_stats()
        print(json.dumps(stats, indent=2))

    elif args.reset:
        limiter.counts = {}
        limiter._save_counts()
        print("✅ Counts reset")

    elif args.check:
        if not args.action_type:
            print("❌ --action-type required with --check")
        else:
            allowed, reason, block_type = limiter.check_can_do(args.action_type)
            status = "✅ Allowed" if allowed else "❌ Blocked"
            print(f"{status}: {reason}")
            if block_type:
                print(f"   Block type: {block_type}")

    else:
        print("Rate Limiter - Gold Tier")
        print("Use --stats, --check, or --reset")
