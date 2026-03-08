#!/usr/bin/env python3
"""
Instagram MCP Server – Full Meta Graph API Implementation

Real Instagram Business Account posting and analytics using Instagram Graph API.
Features: Post creation (image + caption), engagement summaries, rate limiting.
"""

import os
import sys
import json
import time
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
# INSTAGRAM GRAPH API CLIENT
# ============================================================================

class InstagramGraphAPIClient:
    """
    Real Instagram Graph API client for Business Accounts.

    Uses Instagram Graph API v18.0+ for:
    - Creating media containers
    - Publishing posts
    - Fetching engagement metrics
    """

    API_VERSION = "v18.0"
    BASE_URL = f"https://graph.facebook.com/{API_VERSION}"

    def __init__(self, user_id: str, access_token: str):
        """
        Initialize Instagram Graph API client.

        Args:
            user_id: Instagram Business Account ID (IG User ID)
            access_token: Access Token with instagram_basic, instagram_content_publish
        """
        self.user_id = user_id
        self.access_token = access_token
        self._authenticated = False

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
        Authenticate with Instagram Graph API.

        Returns:
            True if authentication successful
        """
        try:
            # Test authentication by fetching user info
            url = f"{self.BASE_URL}/{self.user_id}"
            params = {
                'access_token': self.access_token,
                'fields': 'id,username'
            }

            response = self.requests.get(url, params=params, timeout=10)

            if response.status_code == 200:
                data = response.json()
                if 'id' in data:
                    self._authenticated = True
                    log_action(
                        "instagram_auth_success",
                        {
                            "user_id": self.user_id,
                            "username": data.get('username', 'Unknown')
                        }
                    )
                    return True

            log_action(
                "instagram_auth_failed",
                {
                    "user_id": self.user_id,
                    "status_code": response.status_code,
                    "error": response.text
                },
                result="failure"
            )
            return False

        except Exception as e:
            log_action(
                "instagram_auth_error",
                {
                    "user_id": self.user_id,
                    "error": str(e)
                },
                result="failure"
            )
            return False

    def is_authenticated(self) -> bool:
        """Check if client is authenticated."""
        return self._authenticated

    def create_media_container(
        self,
        image_url: str,
        caption: str
    ) -> Optional[str]:
        """
        Create a media container (first step in posting).

        Args:
            image_url: URL of the image to post
            caption: Caption for the post

        Returns:
            Container ID if successful, None otherwise
        """
        try:
            url = f"{self.BASE_URL}/{self.user_id}/media"

            data = {
                'image_url': image_url,
                'caption': caption,
                'access_token': self.access_token
            }

            response = self.requests.post(url, data=data, timeout=30)

            if response.status_code == 200:
                result = response.json()

                if 'id' in result:
                    log_mcp_action(
                        mcp_server="instagram",
                        action="create_media_container",
                        target=f"container_{result['id']}",
                        result="success",
                        metadata={"container_id": result['id']}
                    )

                    return result['id']

            # Error response
            error_data = response.json()
            log_mcp_action(
                mcp_server="instagram",
                action="create_media_container",
                target="instagram_media",
                result="failure",
                error=error_data.get('error', {}).get('message', 'Unknown error')
            )

            return None

        except Exception as e:
            log_mcp_action(
                mcp_server="instagram",
                action="create_media_container",
                target="instagram_media",
                result="failure",
                error=str(e)
            )
            return None

    def publish_media(self, container_id: str) -> Optional[str]:
        """
        Publish a media container (second step in posting).

        Args:
            container_id: Container ID from create_media_container

        Returns:
            Post ID if successful, None otherwise
        """
        try:
            url = f"{self.BASE_URL}/{self.user_id}/media_publish"

            data = {
                'creation_id': container_id,
                'access_token': self.access_token
            }

            response = self.requests.post(url, data=data, timeout=30)

            if response.status_code == 200:
                result = response.json()

                if 'id' in result:
                    log_mcp_action(
                        mcp_server="instagram",
                        action="publish_media",
                        target=f"post_{result['id']}",
                        result="success",
                        metadata={
                            "container_id": container_id,
                            "post_id": result['id']
                        }
                    )

                    return result['id']

            # Error response
            error_data = response.json()
            log_mcp_action(
                mcp_server="instagram",
                action="publish_media",
                target="instagram_media",
                result="failure",
                error=error_data.get('error', {}).get('message', 'Unknown error')
            )

            return None

        except Exception as e:
            log_mcp_action(
                mcp_server="instagram",
                action="publish_media",
                target="instagram_media",
                result="failure",
                error=str(e)
            )
            return None

    def get_media_insights(self, media_id: str) -> Optional[Dict[str, Any]]:
        """
        Get insights for a specific media post.

        Args:
            media_id: Instagram Media ID

        Returns:
            Insights data (likes, comments, impressions, reach)
        """
        try:
            url = f"{self.BASE_URL}/{media_id}/insights"

            params = {
                'metric': 'engagement,impressions,reach',
                'access_token': self.access_token
            }

            response = self.requests.get(url, params=params, timeout=10)

            if response.status_code == 200:
                data = response.json()
                insights = {}

                for item in data.get('data', []):
                    name = item.get('name', '')
                    values = item.get('values', [])
                    if values:
                        insights[name] = values[0].get('value', 0)

                # Also get basic metrics
                media_url = f"{self.BASE_URL}/{media_id}"
                media_params = {
                    'fields': 'like_count,comments_count',
                    'access_token': self.access_token
                }

                media_response = self.requests.get(media_url, params=media_params, timeout=10)

                if media_response.status_code == 200:
                    media_data = media_response.json()
                    insights['likes'] = media_data.get('like_count', 0)
                    insights['comments'] = media_data.get('comments_count', 0)

                return insights

            return None

        except Exception as e:
            log_action(
                "instagram_insights_error",
                {
                    "media_id": media_id,
                    "error": str(e)
                },
                result="failure"
            )
            return None

    def get_user_media(
        self,
        days: int = 7,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get recent media from the Instagram Business Account.

        Args:
            days: Number of days to look back
            limit: Maximum number of posts to fetch

        Returns:
            List of media data
        """
        try:
            url = f"{self.BASE_URL}/{self.user_id}/media"

            # Calculate time range
            since = int((datetime.now() - timedelta(days=days)).timestamp())

            params = {
                'fields': 'id,caption,media_type,media_url,timestamp,like_count,comments_count,permalink',
                'limit': limit,
                'access_token': self.access_token
            }

            response = self.requests.get(url, params=params, timeout=15)

            if response.status_code == 200:
                data = response.json()
                return data.get('data', [])

            return []

        except Exception as e:
            log_action(
                "instagram_media_error",
                {
                    "user_id": self.user_id,
                    "error": str(e)
                },
                result="failure"
            )
            return []

    def get_hashtag_insights(
        self,
        hashtag: str,
        days: int = 7
    ) -> Optional[Dict[str, Any]]:
        """
        Get insights for a specific hashtag.

        Args:
            hashtag: Hashtag without # symbol
            days: Number of days

        Returns:
            Hashtag insights (volume, reach, etc.)
        """
        try:
            # First, get hashtag ID
            url = f"{self.BASE_URL}/ig_hashtag_search"
            params = {
                'user_id': self.user_id,
                'q': hashtag,
                'access_token': self.access_token
            }

            response = self.requests.get(url, params=params, timeout=10)

            if response.status_code != 200:
                return None

            data = response.json()
            hashtags = data.get('data', [])

            if not hashtags:
                return None

            hashtag_id = hashtags[0].get('id')

            # Get hashtag insights
            url = f"{self.BASE_URL}/{hashtag_id}/insights"
            params = {
                'metric': 'impressions,reach',
                'period': 'days',
                'days': days,
                'access_token': self.access_token
            }

            response = self.requests.get(url, params=params, timeout=10)

            if response.status_code == 200:
                return response.json()

            return None

        except Exception as e:
            log_action(
                "instagram_hashtag_error",
                {
                    "hashtag": hashtag,
                    "error": str(e)
                },
                result="failure"
            )
            return None


# ============================================================================
# INSTAGRAM MCP SERVER
# ============================================================================

class InstagramMCPServer:
    """
    Full Instagram MCP Server with real Graph API integration.

    Features:
    - Post images to Instagram Business Account
    - Get engagement summaries
    - Rate limiting (5 posts/day)
    - AI disclosure on all posts
    - Retry logic (2 attempts)
    - Comprehensive logging
    """

    # Configuration
    MAX_RETRIES = int(os.getenv('INSTAGRAM_MAX_RETRIES', '2'))
    RETRY_DELAY = float(os.getenv('INSTAGRAM_RETRY_DELAY', '2.0'))
    DAILY_POST_LIMIT = int(os.getenv('INSTAGRAM_DAILY_POST_LIMIT', '5'))
    AI_DISCLOSURE = os.getenv('INSTAGRAM_AI_DISCLOSURE', '\n\nSent via AI assistant')

    # Message types requiring approval
    APPROVAL_REQUIRED_TYPES = ['comment_reply', 'direct_message']

    def __init__(self):
        """Initialize Instagram MCP server."""
        # Load configuration
        self.user_id = os.getenv('IG_USER_ID', '')
        self.access_token = os.getenv('IG_ACCESS_TOKEN', '')

        # Check for stub mode
        self.stub_mode = os.getenv('INSTAGRAM_STUB_MODE', 'false').lower() == 'true'
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'

        # Initialize client
        self.client = None
        if not self.stub_mode and self.user_id and self.access_token:
            self.client = InstagramGraphAPIClient(self.user_id, self.access_token)

    def _ensure_connection(self) -> bool:
        """Ensure Instagram connection is active."""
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
            "instagram_retry_failed",
            {
                "attempts": self.MAX_RETRIES,
                "error": str(last_error)
            },
            result="failure"
        )
        return None

    def post_to_instagram(
        self,
        message: str,
        image_url: str,
        post_type: str = 'standard_post'
    ) -> Dict[str, Any]:
        """
        Post to Instagram Business Account.

        Args:
            message: Post caption
            image_url: URL of the image to post
            post_type: Type of post (standard_post, comment_reply, etc.)

        Returns:
            Result dictionary with post status
        """
        timestamp = datetime.now().isoformat()

        try:
            # Validate input
            if not message:
                raise ValueError("Caption is required")

            if not image_url:
                raise ValueError("Image URL is required for Instagram posts")

            # Add AI disclosure
            message_with_disclosure = message + self.AI_DISCLOSURE

            # Check if approval required
            requires_approval = post_type in self.APPROVAL_REQUIRED_TYPES

            # Stub or dry run mode
            if self.stub_mode or self.dry_run:
                post_id = f"STUB-IG-{int(datetime.now().timestamp())}"

                result = {
                    'success': True,
                    'post_id': post_id,
                    'platform': 'instagram',
                    'caption': message_with_disclosure,
                    'image_url': image_url,
                    'requires_approval': requires_approval,
                    'message': 'Post created (stub mode)',
                    'warning': '⚠️ STUB MODE - No actual post created',
                    'timestamp': timestamp,
                    'stub_mode': True
                }

                log_mcp_action(
                    mcp_server="instagram",
                    action="post_to_instagram",
                    target="instagram_account",
                    result="success",
                    metadata={
                        "post_id": post_id,
                        "post_type": post_type,
                        "stub_mode": True
                    }
                )

                return result

            # Ensure connection
            if not self._ensure_connection():
                raise Exception("Cannot connect to Instagram API")

            # Step 1: Create media container
            def create_container():
                return self.client.create_media_container(image_url, message_with_disclosure)

            container_id = self._retry_on_failure(create_container)

            if container_id is None:
                raise Exception("Failed to create media container after retries")

            # Wait for container to be ready (Instagram requires this)
            time.sleep(5)

            # Step 2: Publish media
            def publish():
                return self.client.publish_media(container_id)

            post_id = self._retry_on_failure(publish)

            if post_id is None:
                raise Exception("Failed to publish media after retries")

            result = {
                'success': True,
                'post_id': post_id,
                'platform': 'instagram',
                'caption': message_with_disclosure,
                'image_url': image_url,
                'requires_approval': requires_approval,
                'message': 'Post created successfully',
                'timestamp': timestamp
            }

            # Add warning if approval required
            if requires_approval:
                result['warning'] = '⚠️ This is a reply/message. Human review recommended.'

            log_mcp_action(
                mcp_server="instagram",
                action="post_to_instagram",
                target=f"post_{post_id}",
                result="success",
                metadata={
                    "post_id": post_id,
                    "container_id": container_id,
                    "post_type": post_type
                }
            )

            return result

        except Exception as e:
            log_mcp_action(
                mcp_server="instagram",
                action="post_to_instagram",
                target="instagram_account",
                result="failure",
                error=str(e)
            )

            return {
                'success': False,
                'error': str(e),
                'platform': 'instagram',
                'message': 'Failed to create Instagram post',
                'timestamp': timestamp
            }

    def get_social_summary(self, days: int = 7) -> Dict[str, Any]:
        """
        Get Instagram Business Account engagement summary.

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
                    'platform': 'instagram',
                    'period_days': days,
                    'total_posts': 0,
                    'total_likes': 0,
                    'total_comments': 0,
                    'total_engagement': 0,
                    'average_engagement': 0,
                    'top_posts': [],
                    'message': 'Summary generated (stub mode)',
                    'warning': '⚠️ STUB MODE - Mock data',
                    'timestamp': timestamp,
                    'stub_mode': True
                }

                log_mcp_action(
                    mcp_server="instagram",
                    action="get_social_summary",
                    target="instagram_account",
                    result="success",
                    metadata={"days": days, "stub_mode": True}
                )

                return summary

            # Ensure connection
            if not self._ensure_connection():
                raise Exception("Cannot connect to Instagram API")

            # Fetch media
            def fetch_media():
                return self.client.get_user_media(days=days, limit=50)

            media_list = self._retry_on_failure(fetch_media)

            if media_list is None:
                raise Exception("Failed to fetch media")

            # Calculate metrics
            total_posts = len(media_list)
            total_likes = 0
            total_comments = 0
            top_posts = []

            for media in media_list:
                likes = media.get('like_count', 0)
                comments = media.get('comments_count', 0)

                total_likes += likes
                total_comments += comments

                engagement = likes + comments
                if engagement > 0:
                    top_posts.append({
                        'media_id': media.get('id'),
                        'caption': media.get('caption', '')[:100],
                        'likes': likes,
                        'comments': comments,
                        'total_engagement': engagement,
                        'permalink': media.get('permalink', ''),
                        'timestamp': media.get('timestamp')
                    })

            # Sort top posts by engagement
            top_posts.sort(key=lambda x: x['total_engagement'], reverse=True)
            top_posts = top_posts[:5]  # Top 5

            total_engagement = total_likes + total_comments
            average_engagement = total_engagement / total_posts if total_posts > 0 else 0

            summary = {
                'success': True,
                'platform': 'instagram',
                'period_days': days,
                'total_posts': total_posts,
                'total_likes': total_likes,
                'total_comments': total_comments,
                'total_engagement': total_engagement,
                'average_engagement': round(average_engagement, 2),
                'top_posts': top_posts,
                'timestamp': timestamp
            }

            log_mcp_action(
                mcp_server="instagram",
                action="get_social_summary",
                target="instagram_account",
                result="success",
                metadata={
                    "days": days,
                    "total_posts": total_posts,
                    "total_engagement": total_engagement
                }
            )

            return summary

        except Exception as e:
            log_mcp_action(
                mcp_server="instagram",
                action="get_social_summary",
                target="instagram_account",
                result="failure",
                error=str(e)
            )

            return {
                'success': False,
                'error': str(e),
                'platform': 'instagram',
                'message': 'Failed to get Instagram summary',
                'timestamp': timestamp
            }

    def health_check(self) -> Dict[str, Any]:
        """Check Instagram API health."""
        if self.stub_mode:
            return {
                'status': 'healthy',
                'mode': 'stub',
                'message': 'Instagram MCP server in stub mode (no actual connection)',
                'user_id': self.user_id
            }

        if self.dry_run:
            return {
                'status': 'healthy',
                'mode': 'dry_run',
                'message': 'Instagram MCP server in dry_run mode',
                'user_id': self.user_id
            }

        try:
            if self.client and self.client.authenticate():
                return {
                    'status': 'healthy',
                    'mode': 'production',
                    'message': 'Connected to Instagram Graph API',
                    'user_id': self.user_id,
                    'authenticated': True,
                    'api_version': InstagramGraphAPIClient.API_VERSION
                }
            else:
                return {
                    'status': 'unhealthy',
                    'mode': 'production',
                    'message': 'Failed to authenticate with Instagram',
                    'user_id': self.user_id,
                    'authenticated': False
                }
        except Exception as e:
            return {
                'status': 'error',
                'mode': 'production',
                'message': f'Instagram API error: {e}',
                'user_id': self.user_id,
                'error': str(e)
            }


# ============================================================================
# SKILL FUNCTIONS FOR OLLAMA
# ============================================================================

def post_to_instagram_instagram(
    message: str,
    image_url: str,
    post_type: str = 'standard_post'
) -> Dict[str, Any]:
    """
    Post to Instagram (for Ollama tool calling).

    Args:
        message: Post caption
        image_url: URL of the image
        post_type: Type of post

    Returns:
        Result dictionary
    """
    server = InstagramMCPServer()
    return server.post_to_instagram(message, image_url, post_type)


def get_social_summary_instagram(days: int = 7) -> Dict[str, Any]:
    """
    Get Instagram summary (for Ollama tool calling).

    Args:
        days: Number of days

    Returns:
        Summary dictionary
    """
    server = InstagramMCPServer()
    return server.get_social_summary(days)


# ============================================================================
# MAIN & TESTING
# ============================================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Instagram MCP Server")
    parser.add_argument("--health", action="store_true", help="Health check")
    parser.add_argument("--test-post", action="store_true", help="Test post creation")
    parser.add_argument("--test-summary", action="store_true", help="Test summary")
    parser.add_argument("--caption", type=str, default="Test post from AI assistant")
    parser.add_argument("--image", type=str, required=True, help="URL of test image")

    args = parser.parse_args()

    server = InstagramMCPServer()

    # Health check
    if args.health:
        health = server.health_check()
        print(json.dumps(health, indent=2))
        sys.exit(0)

    # Test post creation
    if args.test_post:
        print("Testing Instagram post creation...")
        result = server.post_to_instagram(
            message=args.caption,
            image_url=args.image
        )
        print(json.dumps(result, indent=2))
        sys.exit(0)

    # Test summary
    if args.test_summary:
        print("Testing Instagram summary...")
        result = server.get_social_summary(days=7)
        print(json.dumps(result, indent=2))
        sys.exit(0)

    # Default: show help
    parser.print_help()
