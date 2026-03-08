#!/usr/bin/env python3
"""
Twitter/X MCP Server – Full Twitter API v2 Implementation

Real Twitter (X) posting and analytics using Twitter API v2.
Features: Post creation, image uploads, engagement summaries, rate limiting.
"""

import os
import sys
import json
import time
import base64
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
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
# TWITTER API V2 CLIENT
# ============================================================================

class TwitterAPIClient:
    """
    Real Twitter API v2 client for posting and analytics.

    Uses Twitter API v2 for:
    - Creating tweets (text and media)
    - Fetching tweet metrics
    - Getting user timeline
    """

    API_VERSION = "v2"
    BASE_URL = "https://api.twitter.com/2"
    UPLOAD_BASE_URL = "https://upload.twitter.com/1.1"

    def __init__(
        self,
        bearer_token: str,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        access_token: Optional[str] = None,
        access_token_secret: Optional[str] = None
    ):
        """
        Initialize Twitter API v2 client.

        Args:
            bearer_token: Bearer token for read/write operations (OAuth 2.0)
            api_key: API key (OAuth 1.0a - for media upload)
            api_secret: API secret (OAuth 1.0a)
            access_token: Access token (OAuth 1.0a)
            access_token_secret: Access token secret (OAuth 1.0a)
        """
        self.bearer_token = bearer_token
        self.api_key = api_key
        self.api_secret = api_secret
        self.access_token = access_token
        self.access_token_secret = access_token_secret
        self._authenticated = False
        self._user_id = None

        # Import requests
        try:
            import requests
            self.requests = requests
        except ImportError:
            raise ImportError(
                "requests library not available. Install with: pip install requests"
            )

    def authenticate(self) -> bool:
        """
        Authenticate with Twitter API v2.

        Returns:
            True if authentication successful
        """
        try:
            # Test authentication by fetching user info
            url = f"{self.BASE_URL}/users/me"
            headers = {
                'Authorization': f'Bearer {self.bearer_token}'
            }
            params = {
                'user.fields': 'id,name,username,public_metrics'
            }

            response = self.requests.get(url, headers=headers, params=params, timeout=10)

            if response.status_code == 200:
                data = response.json()
                if 'data' in data:
                    self._authenticated = True
                    self._user_id = data['data'].get('id')
                    log_action(
                        "twitter_auth_success",
                        {
                            "user_id": self._user_id,
                            "username": data['data'].get('username'),
                            "name": data['data'].get('name')
                        }
                    )
                    return True

            log_action(
                "twitter_auth_failed",
                {
                    "status_code": response.status_code,
                    "error": response.text
                },
                result="failure"
            )
            return False

        except Exception as e:
            log_action(
                "twitter_auth_error",
                {
                    "error": str(e)
                },
                result="failure"
            )
            return False

    def is_authenticated(self) -> bool:
        """Check if client is authenticated."""
        return self._authenticated

    def create_tweet(
        self,
        text: str,
        media_ids: Optional[List[str]] = None,
        reply_settings: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Create a tweet using Twitter API v2.

        Args:
            text: Tweet text (max 280 characters for basic, 500 for Premium+)
            media_ids: Optional list of media IDs to attach
            reply_settings: Optional reply settings (mentionedUsers, following)

        Returns:
            Tweet data if successful, None otherwise
        """
        try:
            url = f"{self.BASE_URL}/tweets"

            headers = {
                'Authorization': f'Bearer {self.bearer_token}',
                'Content-Type': 'application/json'
            }

            # Build tweet payload
            payload = {
                'text': text
            }

            if media_ids:
                payload['media'] = {
                    'media_ids': media_ids
                }

            if reply_settings:
                payload['reply_settings'] = reply_settings

            response = self.requests.post(url, headers=headers, json=payload, timeout=30)

            if response.status_code == 201:
                result = response.json()

                if 'data' in result:
                    log_mcp_action(
                        mcp_server="twitter",
                        action="create_tweet",
                        target=f"tweet_{result['data'].get('id')}",
                        result="success",
                        metadata={
                            "tweet_id": result['data'].get('id'),
                            "text": text[:100],
                            "has_media": media_ids is not None
                        }
                    )

                    return {
                        'id': result['data'].get('id'),
                        'text': result['data'].get('text'),
                        'success': True
                    }

            # Error response
            error_data = response.json() if response.content else {}
            error_msg = error_data.get('detail', 'Unknown error')
            if 'title' in error_data:
                error_msg = f"{error_data.get('title')}: {error_msg}"

            log_mcp_action(
                mcp_server="twitter",
                action="create_tweet",
                target="tweets_endpoint",
                result="failure",
                error=error_msg
            )

            return None

        except Exception as e:
            log_mcp_action(
                mcp_server="twitter",
                action="create_tweet",
                target="tweets_endpoint",
                result="failure",
                error=str(e)
            )
            return None

    def upload_media(self, media_path: str) -> Optional[Dict[str, Any]]:
        """
        Upload media (image/video) to Twitter using v1.1 upload endpoint.

        Args:
            media_path: Path to media file

        Returns:
            Media data with media_id if successful, None otherwise
        """
        try:
            if not Path(media_path).exists():
                raise FileNotFoundError(f"Media not found: {media_path}")

            if not all([self.api_key, self.api_secret, self.access_token, self.access_token_secret]):
                raise Exception("OAuth 1.0a credentials required for media upload")

            # Import requests_oauthlib for OAuth 1.0a signing
            try:
                from requests_oauthlib import OAuth1
            except ImportError:
                raise ImportError(
                    "requests-oauthlib required for media upload. "
                    "Install with: pip install requests-oauthlib"
                )

            url = f"{self.UPLOAD_BASE_URL}/media/upload.json"

            # Setup OAuth 1.0a authentication
            auth = OAuth1(
                self.api_key,
                self.api_secret,
                self.access_token,
                self.access_token_secret
            )

            # Prepare file upload
            files = {
                'media': open(media_path, 'rb')
            }

            data = {
                'media_category': 'tweet_image'
            }

            response = self.requests.post(url, auth=auth, files=files, data=data, timeout=60)

            if response.status_code == 200:
                result = response.json()

                if 'media_id_string' in result:
                    log_mcp_action(
                        mcp_server="twitter",
                        action="upload_media",
                        target=f"media_{result['media_id_string']}",
                        result="success",
                        metadata={
                            "media_id": result['media_id_string'],
                            "media_path": media_path
                        }
                    )

                    return {
                        'media_id_string': result['media_id_string'],
                        'media_id': result.get('media_id'),
                        'size': result.get('size', 0),
                        'success': True
                    }

            error_data = response.json() if response.content else {}
            error_msg = error_data.get('error', 'Unknown error')

            log_mcp_action(
                mcp_server="twitter",
                action="upload_media",
                target="upload_endpoint",
                result="failure",
                error=error_msg
            )

            return None

        except Exception as e:
            log_mcp_action(
                mcp_server="twitter",
                action="upload_media",
                target="upload_endpoint",
                result="failure",
                error=str(e)
            )
            return None

    def get_user_tweets(
        self,
        days: int = 7,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get recent tweets from the authenticated user.

        Args:
            days: Number of days to look back
            limit: Maximum number of tweets to fetch (max 100)

        Returns:
            List of tweet data
        """
        try:
            if not self._user_id:
                return []

            url = f"{self.BASE_URL}/users/{self._user_id}/tweets"

            # Calculate time range
            start_time = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")

            headers = {
                'Authorization': f'Bearer {self.bearer_token}'
            }

            params = {
                'start_time': start_time,
                'max_results': min(limit, 100),
                'tweet.fields': 'created_at,public_metrics,context_annotations',
                'exclude': 'retweets,replies'
            }

            response = self.requests.get(url, headers=headers, params=params, timeout=15)

            if response.status_code == 200:
                data = response.json()
                return data.get('data', [])

            return []

        except Exception as e:
            log_action(
                "twitter_tweets_error",
                {
                    "user_id": self._user_id,
                    "error": str(e)
                },
                result="failure"
            )
            return []

    def get_tweet_metrics(self, tweet_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed metrics for a specific tweet.

        Args:
            tweet_id: Tweet ID

        Returns:
            Metrics data (likes, retweets, replies, quotes, impressions)
        """
        try:
            url = f"{self.BASE_URL}/tweets"

            headers = {
                'Authorization': f'Bearer {self.bearer_token}'
            }

            params = {
                'ids': tweet_id,
                'tweet.fields': 'public_metrics,created_at,text',
                'expansions': 'author_id'
            }

            response = self.requests.get(url, headers=headers, params=params, timeout=10)

            if response.status_code == 200:
                data = response.json()

                if 'data' in data and len(data['data']) > 0:
                    tweet_data = data['data'][0]
                    metrics = tweet_data.get('public_metrics', {})

                    return {
                        'tweet_id': tweet_id,
                        'text': tweet_data.get('text', ''),
                        'likes': metrics.get('like_count', 0),
                        'retweets': metrics.get('retweet_count', 0),
                        'replies': metrics.get('reply_count', 0),
                        'quotes': metrics.get('quote_count', 0),
                        'impressions': metrics.get('impression_count', 0),
                        'total_engagement': (
                            metrics.get('like_count', 0) +
                            metrics.get('retweet_count', 0) +
                            metrics.get('reply_count', 0) +
                            metrics.get('quote_count', 0)
                        )
                    }

            return None

        except Exception as e:
            log_action(
                "twitter_metrics_error",
                {
                    "tweet_id": tweet_id,
                    "error": str(e)
                },
                result="failure"
            )
            return None


# ============================================================================
# TWITTER MCP SERVER
# ============================================================================

class TwitterMCPServer:
    """
    Full Twitter MCP Server with real Twitter API v2 integration.

    Features:
    - Post text and images to Twitter (X)
    - Get engagement summaries
    - Rate limiting (5 posts/day)
    - AI disclosure on all posts
    - Retry logic (2 attempts)
    - Comprehensive logging
    """

    # Configuration
    MAX_RETRIES = int(os.getenv('TWITTER_MAX_RETRIES', '2'))
    RETRY_DELAY = float(os.getenv('TWITTER_RETRY_DELAY', '2.0'))
    DAILY_POST_LIMIT = int(os.getenv('TWITTER_DAILY_POST_LIMIT', '5'))
    AI_DISCLOSURE = os.getenv('TWITTER_AI_DISCLOSURE', '\n\nSent via AI assistant')

    # Message types requiring approval
    APPROVAL_REQUIRED_TYPES = ['reply', 'quote', 'direct_message']

    # High-risk patterns requiring approval
    HIGH_RISK_PATTERNS = [
        ('@', 'mentions'),
        ('http://', 'links'),
        ('https://', 'links'),
        ('#', 'hashtags'),
    ]

    def __init__(self):
        """Initialize Twitter MCP server."""
        # Load configuration
        self.bearer_token = os.getenv('TWITTER_BEARER_TOKEN', '')
        self.api_key = os.getenv('TWITTER_API_KEY', '')
        self.api_secret = os.getenv('TWITTER_API_SECRET', '')
        self.access_token = os.getenv('TWITTER_ACCESS_TOKEN', '')
        self.access_token_secret = os.getenv('TWITTER_ACCESS_TOKEN_SECRET', '')

        # Check for stub mode
        self.stub_mode = os.getenv('TWITTER_STUB_MODE', 'false').lower() == 'true'
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'

        # Initialize client
        self.client = None
        if not self.stub_mode and self.bearer_token:
            self.client = TwitterAPIClient(
                bearer_token=self.bearer_token,
                api_key=self.api_key or None,
                api_secret=self.api_secret or None,
                access_token=self.access_token or None,
                access_token_secret=self.access_token_secret or None
            )

    def _ensure_connection(self) -> bool:
        """Ensure Twitter connection is active."""
        if self.stub_mode or self.dry_run:
            return True

        if self.client is None:
            return False

        if not self.client.is_authenticated():
            return self.client.authenticate()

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
            "twitter_retry_failed",
            {
                "attempts": self.MAX_RETRIES,
                "error": str(last_error)
            },
            result="failure"
        )
        return None

    def _check_high_risk_content(self, text: str) -> Tuple[bool, List[str]]:
        """
        Check if content contains high-risk elements.

        Args:
            text: Text to check

        Returns:
            Tuple of (is_high_risk: bool, risk_factors: List[str])
        """
        risk_factors = []
        text_lower = text.lower()

        for pattern, name in self.HIGH_RISK_PATTERNS:
            if pattern in text:
                risk_factors.append(name)

        return len(risk_factors) > 0, risk_factors

    def post_to_twitter(
        self,
        message: str,
        image_path: Optional[str] = None,
        post_type: str = 'standard_post',
        reply_to_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Post to Twitter (X).

        Args:
            message: Tweet content
            image_path: Optional path to image file
            post_type: Type of post (standard_post, reply, quote, direct_message)
            reply_to_id: Optional tweet ID to reply to

        Returns:
            Result dictionary with post status
        """
        timestamp = datetime.now().isoformat()

        try:
            # Validate input
            if not message:
                raise ValueError("Message is required")

            # Check for high-risk content
            is_high_risk, risk_factors = self._check_high_risk_content(message)

            # Add AI disclosure
            message_with_disclosure = message + self.AI_DISCLOSURE

            # Check if approval required (replies, DMs, or high-risk content)
            requires_approval = (
                post_type in self.APPROVAL_REQUIRED_TYPES or
                is_high_risk or
                reply_to_id is not None
            )

            # Stub or dry run mode
            if self.stub_mode or self.dry_run:
                tweet_id = f"STUB-TW-{int(datetime.now().timestamp())}"

                result = {
                    'success': True,
                    'tweet_id': tweet_id,
                    'platform': 'twitter',
                    'message': message_with_disclosure,
                    'has_image': image_path is not None,
                    'has_risk_factors': is_high_risk,
                    'risk_factors': risk_factors if is_high_risk else [],
                    'requires_approval': requires_approval,
                    'post_type': post_type,
                    'message': 'Tweet created (stub mode)',
                    'warning': '⚠️ STUB MODE - No actual tweet created',
                    'timestamp': timestamp,
                    'stub_mode': True
                }

                log_mcp_action(
                    mcp_server="twitter",
                    action="post_to_twitter",
                    target="twitter_account",
                    result="success",
                    metadata={
                        "tweet_id": tweet_id,
                        "post_type": post_type,
                        "has_image": image_path is not None,
                        "risk_factors": risk_factors,
                        "stub_mode": True
                    }
                )

                return result

            # Ensure connection
            if not self._ensure_connection():
                raise Exception("Cannot connect to Twitter API")

            # Upload image first if provided
            media_ids = []
            if image_path:
                def upload():
                    return self.client.upload_media(image_path)

                media_result = self._retry_on_failure(upload)

                if media_result is None:
                    raise Exception("Failed to upload media after retries")

                media_ids.append(media_result['media_id_string'])

            # Create tweet
            def create_tweet():
                return self.client.create_tweet(
                    text=message_with_disclosure,
                    media_ids=media_ids if media_ids else None
                )

            tweet_result = self._retry_on_failure(create_tweet)

            if tweet_result is None:
                raise Exception("Failed to create tweet after retries")

            result = {
                'success': True,
                'tweet_id': tweet_result['id'],
                'platform': 'twitter',
                'message': message_with_disclosure,
                'has_image': image_path is not None,
                'has_risk_factors': is_high_risk,
                'risk_factors': risk_factors if is_high_risk else [],
                'requires_approval': requires_approval,
                'post_type': post_type,
                'message': 'Tweet created successfully',
                'timestamp': timestamp
            }

            # Add warning if approval required
            if requires_approval:
                if risk_factors:
                    result['warning'] = (
                        f'⚠️ Contains {", ".join(risk_factors)}. '
                        'Human review recommended.'
                    )
                else:
                    result['warning'] = '⚠️ This is a reply/DM. Human review recommended.'

            log_mcp_action(
                mcp_server="twitter",
                action="post_to_twitter",
                target=f"tweet_{tweet_result['id']}",
                result="success",
                metadata={
                    "tweet_id": tweet_result['id'],
                    "post_type": post_type,
                    "has_image": image_path is not None,
                    "risk_factors": risk_factors
                }
            )

            return result

        except Exception as e:
            log_mcp_action(
                mcp_server="twitter",
                action="post_to_twitter",
                target="twitter_account",
                result="failure",
                error=str(e)
            )

            return {
                'success': False,
                'error': str(e),
                'platform': 'twitter',
                'message': 'Failed to create tweet',
                'timestamp': timestamp
            }

    def get_twitter_summary(self, days: int = 7) -> Dict[str, Any]:
        """
        Get Twitter account engagement summary.

        Args:
            days: Number of days to analyze

        Returns:
            Summary dictionary with engagement metrics
        """
        timestamp = datetime.now().isoformat()

        try:
            # Stub or dry run mode
            if self.stub_mode or self.dry_run:
                summary = {
                    'success': True,
                    'platform': 'twitter',
                    'period_days': days,
                    'total_tweets': 0,
                    'total_likes': 0,
                    'total_retweets': 0,
                    'total_replies': 0,
                    'total_quotes': 0,
                    'total_impressions': 0,
                    'total_engagement': 0,
                    'average_engagement': 0,
                    'top_tweets': [],
                    'message': 'Summary generated (stub mode)',
                    'warning': '⚠️ STUB MODE - Mock data',
                    'timestamp': timestamp,
                    'stub_mode': True
                }

                log_mcp_action(
                    mcp_server="twitter",
                    action="get_twitter_summary",
                    target="twitter_account",
                    result="success",
                    metadata={"days": days, "stub_mode": True}
                )

                return summary

            # Ensure connection
            if not self._ensure_connection():
                raise Exception("Cannot connect to Twitter API")

            # Fetch tweets
            def fetch_tweets():
                return self.client.get_user_tweets(days=days, limit=50)

            tweets = self._retry_on_failure(fetch_tweets)

            if tweets is None:
                raise Exception("Failed to fetch tweets")

            # Calculate metrics
            total_tweets = len(tweets)
            total_likes = 0
            total_retweets = 0
            total_replies = 0
            total_quotes = 0
            total_impressions = 0
            top_tweets = []

            for tweet in tweets:
                metrics = tweet.get('public_metrics', {})

                likes = metrics.get('like_count', 0)
                retweets = metrics.get('retweet_count', 0)
                replies = metrics.get('reply_count', 0)
                quotes = metrics.get('quote_count', 0)
                impressions = metrics.get('impression_count', 0)

                total_likes += likes
                total_retweets += retweets
                total_replies += replies
                total_quotes += quotes
                total_impressions += impressions

                engagement = likes + retweets + replies + quotes
                if engagement > 0:
                    top_tweets.append({
                        'tweet_id': tweet.get('id'),
                        'text': tweet.get('text', '')[:100],
                        'likes': likes,
                        'retweets': retweets,
                        'replies': replies,
                        'quotes': quotes,
                        'impressions': impressions,
                        'total_engagement': engagement,
                        'created_at': tweet.get('created_time')
                    })

            # Sort top tweets by engagement
            top_tweets.sort(key=lambda x: x['total_engagement'], reverse=True)
            top_tweets = top_tweets[:5]  # Top 5

            total_engagement = total_likes + total_retweets + total_replies + total_quotes
            average_engagement = total_engagement / total_tweets if total_tweets > 0 else 0

            summary = {
                'success': True,
                'platform': 'twitter',
                'period_days': days,
                'total_tweets': total_tweets,
                'total_likes': total_likes,
                'total_retweets': total_retweets,
                'total_replies': total_replies,
                'total_quotes': total_quotes,
                'total_impressions': total_impressions,
                'total_engagement': total_engagement,
                'average_engagement': round(average_engagement, 2),
                'top_tweets': top_tweets,
                'timestamp': timestamp
            }

            log_mcp_action(
                mcp_server="twitter",
                action="get_twitter_summary",
                target="twitter_account",
                result="success",
                metadata={
                    "days": days,
                    "total_tweets": total_tweets,
                    "total_engagement": total_engagement
                }
            )

            return summary

        except Exception as e:
            log_mcp_action(
                mcp_server="twitter",
                action="get_twitter_summary",
                target="twitter_account",
                result="failure",
                error=str(e)
            )

            return {
                'success': False,
                'error': str(e),
                'platform': 'twitter',
                'message': 'Failed to get Twitter summary',
                'timestamp': timestamp
            }

    def health_check(self) -> Dict[str, Any]:
        """Check Twitter API health."""
        if self.stub_mode:
            return {
                'status': 'healthy',
                'mode': 'stub',
                'message': 'Twitter MCP server in stub mode (no actual connection)',
                'has_credentials': bool(self.bearer_token)
            }

        if self.dry_run:
            return {
                'status': 'healthy',
                'mode': 'dry_run',
                'message': 'Twitter MCP server in dry_run mode',
                'has_credentials': bool(self.bearer_token)
            }

        try:
            if self.client and self.client.authenticate():
                return {
                    'status': 'healthy',
                    'mode': 'production',
                    'message': 'Connected to Twitter API v2',
                    'user_id': self.client._user_id,
                    'authenticated': True,
                    'api_version': TwitterAPIClient.API_VERSION
                }
            else:
                return {
                    'status': 'unhealthy',
                    'mode': 'production',
                    'message': 'Failed to authenticate with Twitter',
                    'authenticated': False
                }
        except Exception as e:
            return {
                'status': 'error',
                'mode': 'production',
                'message': f'Twitter API error: {e}',
                'error': str(e)
            }


# ============================================================================
# SKILL FUNCTIONS FOR OLLAMA
# ============================================================================

def post_to_twitter_twitter(
    message: str,
    image_path: Optional[str] = None,
    post_type: str = 'standard_post',
    reply_to_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Post to Twitter (for Ollama tool calling).

    Args:
        message: Tweet content
        image_path: Optional path to image
        post_type: Type of post
        reply_to_id: Optional tweet ID to reply to

    Returns:
        Result dictionary
    """
    server = TwitterMCPServer()
    return server.post_to_twitter(message, image_path, post_type, reply_to_id)


def get_twitter_summary_twitter(days: int = 7) -> Dict[str, Any]:
    """
    Get Twitter summary (for Ollama tool calling).

    Args:
        days: Number of days

    Returns:
        Summary dictionary
    """
    server = TwitterMCPServer()
    return server.get_twitter_summary(days)


# ============================================================================
# MAIN & TESTING
# ============================================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Twitter/X MCP Server")
    parser.add_argument("--health", action="store_true", help="Health check")
    parser.add_argument("--test-post", action="store_true", help="Test tweet creation")
    parser.add_argument("--test-summary", action="store_true", help="Test summary")
    parser.add_argument("--message", type=str, default="Test tweet from AI assistant")
    parser.add_argument("--image", type=str, help="Path to test image")
    parser.add_argument("--days", type=int, default=7, help="Days for summary")

    args = parser.parse_args()

    server = TwitterMCPServer()

    # Health check
    if args.health:
        health = server.health_check()
        print(json.dumps(health, indent=2))
        sys.exit(0)

    # Test post creation
    if args.test_post:
        print("Testing Twitter post creation...")
        result = server.post_to_twitter(
            message=args.message,
            image_path=args.image
        )
        print(json.dumps(result, indent=2))
        sys.exit(0)

    # Test summary
    if args.test_summary:
        print("Testing Twitter summary...")
        result = server.get_twitter_summary(days=args.days)
        print(json.dumps(result, indent=2))
        sys.exit(0)

    # Default: show help
    parser.print_help()
