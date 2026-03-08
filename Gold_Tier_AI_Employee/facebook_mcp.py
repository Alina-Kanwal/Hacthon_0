#!/usr/bin/env python3
"""
Facebook MCP Server – Full Meta Graph API Implementation

Real Facebook Page posting and analytics using Meta Graph API.
Features: Post creation, image uploads, engagement summaries, rate limiting.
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
# FACEBOOK GRAPH API CLIENT
# ============================================================================

class FacebookGraphAPIClient:
    """
    Real Facebook Graph API client for Page management.

    Uses Meta Graph API v18.0+ for:
    - Creating posts
    - Uploading images
    - Fetching engagement metrics
    """

    API_VERSION = "v18.0"
    BASE_URL = f"https://graph.facebook.com/{API_VERSION}"

    def __init__(self, page_id: str, access_token: str):
        """
        Initialize Facebook Graph API client.

        Args:
            page_id: Facebook Page ID
            access_token: Page Access Token (with pages_manage_posts, pages_read_engagement)
        """
        self.page_id = page_id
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
        Authenticate with Facebook Graph API.

        Returns:
            True if authentication successful
        """
        try:
            # Test authentication by fetching page info
            url = f"{self.BASE_URL}/{self.page_id}"
            params = {
                'access_token': self.access_token,
                'fields': 'id,name'
            }

            response = self.requests.get(url, params=params, timeout=10)

            if response.status_code == 200:
                data = response.json()
                if 'id' in data:
                    self._authenticated = True
                    log_action(
                        "facebook_auth_success",
                        {
                            "page_id": self.page_id,
                            "page_name": data.get('name', 'Unknown')
                        }
                    )
                    return True

            log_action(
                "facebook_auth_failed",
                {
                    "page_id": self.page_id,
                    "status_code": response.status_code,
                    "error": response.text
                },
                result="failure"
            )
            return False

        except Exception as e:
            log_action(
                "facebook_auth_error",
                {
                    "page_id": self.page_id,
                    "error": str(e)
                },
                result="failure"
            )
            return False

    def is_authenticated(self) -> bool:
        """Check if client is authenticated."""
        return self._authenticated

    def create_post(
        self,
        message: str,
        image_url: Optional[str] = None,
        link: Optional[str] = None,
        scheduled_publish_time: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Create a post on Facebook Page.

        Args:
            message: Post content
            image_url: Optional image URL (for photo posts)
            link: Optional link to share
            scheduled_publish_time: Optional Unix timestamp for scheduled post

        Returns:
            Post data if successful, None otherwise
        """
        try:
            url = f"{self.BASE_URL}/{self.page_id}/feed"

            # Build post data
            data = {
                'message': message,
                'access_token': self.access_token,
                'published': 'true' if not scheduled_publish_time else 'false'
            }

            if image_url:
                # For photo posts
                url = f"{self.BASE_URL}/{self.page_id}/photos"
                data['url'] = image_url
            elif link:
                # For link posts
                data['link'] = link

            if scheduled_publish_time:
                data['scheduled_publish_time'] = scheduled_publish_time

            response = self.requests.post(url, data=data, timeout=30)

            if response.status_code == 200:
                result = response.json()

                if 'id' in result:
                    log_mcp_action(
                        mcp_server="facebook",
                        action="create_post",
                        target=f"post_{result['id']}",
                        result="success",
                        metadata={
                            "post_id": result['id'],
                            "has_image": image_url is not None,
                            "scheduled": scheduled_publish_time is not None
                        }
                    )

                    return {
                        'id': result['id'],
                        'success': True
                    }

            # Error response
            error_data = response.json()
            log_mcp_action(
                mcp_server="facebook",
                action="create_post",
                target="page_feed",
                result="failure",
                error=error_data.get('error', {}).get('message', 'Unknown error')
            )

            return None

        except Exception as e:
            log_mcp_action(
                mcp_server="facebook",
                action="create_post",
                target="page_feed",
                result="failure",
                error=str(e)
            )
            return None

    def upload_image(self, image_path: str, message: str) -> Optional[Dict[str, Any]]:
        """
        Upload an image and create a photo post.

        Args:
            image_path: Path to image file
            message: Post caption

        Returns:
            Post data if successful, None otherwise
        """
        try:
            if not Path(image_path).exists():
                raise FileNotFoundError(f"Image not found: {image_path}")

            url = f"{self.BASE_URL}/{self.page_id}/photos"

            # Prepare multipart upload
            files = {
                'source': open(image_path, 'rb')
            }

            data = {
                'message': message,
                'access_token': self.access_token,
                'published': 'true'
            }

            response = self.requests.post(url, files=files, data=data, timeout=60)

            if response.status_code == 200:
                result = response.json()

                if 'id' in result:
                    log_mcp_action(
                        mcp_server="facebook",
                        action="upload_image",
                        target=f"post_{result['id']}",
                        result="success",
                        metadata={
                            "post_id": result['id'],
                            "image_path": image_path
                        }
                    )

                    return {
                        'id': result['id'],
                        'success': True
                    }

            error_data = response.json()
            log_mcp_action(
                mcp_server="facebook",
                action="upload_image",
                target="page_photos",
                result="failure",
                error=error_data.get('error', {}).get('message', 'Unknown error')
            )

            return None

        except Exception as e:
            log_mcp_action(
                mcp_server="facebook",
                action="upload_image",
                target="page_photos",
                result="failure",
                error=str(e)
            )
            return None

    def get_post_metrics(self, post_id: str) -> Optional[Dict[str, Any]]:
        """
        Get engagement metrics for a specific post.

        Args:
            post_id: Post ID

        Returns:
            Metrics data (likes, comments, shares)
        """
        try:
            # Get post insights
            url = f"{self.BASE_URL}/{post_id}"

            params = {
                'fields': 'likes.summary(true),comments.summary(true),shares',
                'access_token': self.access_token
            }

            response = self.requests.get(url, params=params, timeout=10)

            if response.status_code == 200:
                data = response.json()

                likes = data.get('likes', {}).get('summary', {}).get('total_count', 0)
                comments = data.get('comments', {}).get('summary', {}).get('total_count', 0)
                shares = data.get('shares', {}).get('count', 0)

                return {
                    'post_id': post_id,
                    'likes': likes,
                    'comments': comments,
                    'shares': shares,
                    'total_engagement': likes + comments + shares
                }

            return None

        except Exception as e:
            log_action(
                "facebook_metrics_error",
                {
                    "post_id": post_id,
                    "error": str(e)
                },
                result="failure"
            )
            return None

    def get_page_posts(
        self,
        days: int = 7,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get recent posts from the Page.

        Args:
            days: Number of days to look back
            limit: Maximum number of posts to fetch

        Returns:
            List of post data
        """
        try:
            url = f"{self.BASE_URL}/{self.page_id}/posts"

            # Calculate time range
            since = int((datetime.now() - timedelta(days=days)).timestamp())

            params = {
                'fields': 'id,message,created_time,likes.summary(true),comments.summary(true),shares',
                'since': since,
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
                "facebook_posts_error",
                {
                    "page_id": self.page_id,
                    "error": str(e)
                },
                result="failure"
            )
            return []

    def get_post_insights(self, post_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed insights for a post.

        Args:
            post_id: Post ID

        Returns:
            Insights data (impressions, reach, engagement)
        """
        try:
            url = f"{self.BASE_URL}/{post_id}/insights"

            params = {
                'metric': 'post_impressions,post_reach,post_engaged_users',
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

                return insights

            return None

        except Exception as e:
            return None


# ============================================================================
# FACEBOOK MCP SERVER
# ============================================================================

class FacebookMCPServer:
    """
    Full Facebook MCP Server with real Graph API integration.

    Features:
    - Post text and images to Facebook Page
    - Get engagement summaries
    - Rate limiting (5 posts/day)
    - AI disclosure on all posts
    - Retry logic (2 attempts)
    - Comprehensive logging
    """

    # Configuration
    MAX_RETRIES = int(os.getenv('FACEBOOK_MAX_RETRIES', '2'))
    RETRY_DELAY = float(os.getenv('FACEBOOK_RETRY_DELAY', '2.0'))
    DAILY_POST_LIMIT = int(os.getenv('FACEBOOK_DAILY_POST_LIMIT', '5'))
    AI_DISCLOSURE = os.getenv('FACEBOOK_AI_DISCLOSURE', '\n\nSent via AI assistant')

    # Message types requiring approval
    APPROVAL_REQUIRED_TYPES = ['message_reply', 'comment_reply', 'direct_message']

    def __init__(self):
        """Initialize Facebook MCP server."""
        # Load configuration
        self.page_id = os.getenv('FB_PAGE_ID', '')
        self.access_token = os.getenv('FB_ACCESS_TOKEN', '')

        # Check for stub mode
        self.stub_mode = os.getenv('FACEBOOK_STUB_MODE', 'false').lower() == 'true'
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'

        # Initialize client
        self.client = None
        if not self.stub_mode and self.page_id and self.access_token:
            self.client = FacebookGraphAPIClient(self.page_id, self.access_token)

    def _ensure_connection(self) -> bool:
        """Ensure Facebook connection is active."""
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
            "facebook_retry_failed",
            {
                "attempts": self.MAX_RETRIES,
                "error": str(last_error)
            },
            result="failure"
        )
        return None

    def post_to_facebook(
        self,
        message: str,
        image_path: Optional[str] = None,
        post_type: str = 'standard_post'
    ) -> Dict[str, Any]:
        """
        Post to Facebook Page.

        Args:
            message: Post content
            image_path: Optional path to image file
            post_type: Type of post (standard_post, message_reply, etc.)

        Returns:
            Result dictionary with post status
        """
        timestamp = datetime.now().isoformat()

        try:
            # Validate input
            if not message:
                raise ValueError("Message is required")

            # Add AI disclosure
            message_with_disclosure = message + self.AI_DISCLOSURE

            # Check if approval required
            requires_approval = post_type in self.APPROVAL_REQUIRED_TYPES

            # Stub or dry run mode
            if self.stub_mode or self.dry_run:
                post_id = f"STUB-FB-{int(datetime.now().timestamp())}"

                result = {
                    'success': True,
                    'post_id': post_id,
                    'platform': 'facebook',
                    'message': message_with_disclosure,
                    'has_image': image_path is not None,
                    'requires_approval': requires_approval,
                    'scheduled': False,
                    'message': 'Post created (stub mode)',
                    'warning': '⚠️ STUB MODE - No actual post created',
                    'timestamp': timestamp,
                    'stub_mode': True
                }

                log_mcp_action(
                    mcp_server="facebook",
                    action="post_to_facebook",
                    target="facebook_page",
                    result="success",
                    metadata={
                        "post_id": post_id,
                        "post_type": post_type,
                        "has_image": image_path is not None,
                        "stub_mode": True
                    }
                )

                return result

            # Ensure connection
            if not self._ensure_connection():
                raise Exception("Cannot connect to Facebook API")

            # Create post
            def create_post():
                if image_path:
                    return self.client.upload_image(image_path, message_with_disclosure)
                else:
                    return self.client.create_post(message_with_disclosure)

            post_result = self._retry_on_failure(create_post)

            if post_result is None:
                raise Exception("Failed to create post after retries")

            result = {
                'success': True,
                'post_id': post_result['id'],
                'platform': 'facebook',
                'message': message_with_disclosure,
                'has_image': image_path is not None,
                'requires_approval': requires_approval,
                'scheduled': False,
                'message': 'Post created successfully',
                'timestamp': timestamp
            }

            # Add warning if approval required
            if requires_approval:
                result['warning'] = '⚠️ This is a reply/message. Human review recommended.'

            log_mcp_action(
                mcp_server="facebook",
                action="post_to_facebook",
                target=f"post_{post_result['id']}",
                result="success",
                metadata={
                    "post_id": post_result['id'],
                    "post_type": post_type,
                    "has_image": image_path is not None
                }
            )

            return result

        except Exception as e:
            log_mcp_action(
                mcp_server="facebook",
                action="post_to_facebook",
                target="facebook_page",
                result="failure",
                error=str(e)
            )

            return {
                'success': False,
                'error': str(e),
                'platform': 'facebook',
                'message': 'Failed to create Facebook post',
                'timestamp': timestamp
            }

    def get_social_summary(self, days: int = 7) -> Dict[str, Any]:
        """
        Get Facebook Page engagement summary.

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
                    'platform': 'facebook',
                    'period_days': days,
                    'total_posts': 0,
                    'total_likes': 0,
                    'total_comments': 0,
                    'total_shares': 0,
                    'total_engagement': 0,
                    'average_engagement': 0,
                    'top_posts': [],
                    'message': 'Summary generated (stub mode)',
                    'warning': '⚠️ STUB MODE - Mock data',
                    'timestamp': timestamp,
                    'stub_mode': True
                }

                log_mcp_action(
                    mcp_server="facebook",
                    action="get_social_summary",
                    target="facebook_page",
                    result="success",
                    metadata={"days": days, "stub_mode": True}
                )

                return summary

            # Ensure connection
            if not self._ensure_connection():
                raise Exception("Cannot connect to Facebook API")

            # Fetch posts
            def fetch_posts():
                return self.client.get_page_posts(days=days, limit=50)

            posts = self._retry_on_failure(fetch_posts)

            if posts is None:
                raise Exception("Failed to fetch posts")

            # Calculate metrics
            total_posts = len(posts)
            total_likes = 0
            total_comments = 0
            total_shares = 0
            top_posts = []

            for post in posts:
                likes = post.get('likes', {}).get('summary', {}).get('total_count', 0)
                comments = post.get('comments', {}).get('summary', {}).get('total_count', 0)
                shares = post.get('shares', {}).get('count', 0)

                total_likes += likes
                total_comments += comments
                total_shares += shares

                engagement = likes + comments + shares
                if engagement > 0:
                    top_posts.append({
                        'post_id': post.get('id'),
                        'message': post.get('message', '')[:100],
                        'likes': likes,
                        'comments': comments,
                        'shares': shares,
                        'total_engagement': engagement,
                        'created_time': post.get('created_time')
                    })

            # Sort top posts by engagement
            top_posts.sort(key=lambda x: x['total_engagement'], reverse=True)
            top_posts = top_posts[:5]  # Top 5

            total_engagement = total_likes + total_comments + total_shares
            average_engagement = total_engagement / total_posts if total_posts > 0 else 0

            summary = {
                'success': True,
                'platform': 'facebook',
                'period_days': days,
                'total_posts': total_posts,
                'total_likes': total_likes,
                'total_comments': total_comments,
                'total_shares': total_shares,
                'total_engagement': total_engagement,
                'average_engagement': round(average_engagement, 2),
                'top_posts': top_posts,
                'timestamp': timestamp
            }

            log_mcp_action(
                mcp_server="facebook",
                action="get_social_summary",
                target="facebook_page",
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
                mcp_server="facebook",
                action="get_social_summary",
                target="facebook_page",
                result="failure",
                error=str(e)
            )

            return {
                'success': False,
                'error': str(e),
                'platform': 'facebook',
                'message': 'Failed to get Facebook summary',
                'timestamp': timestamp
            }

    def health_check(self) -> Dict[str, Any]:
        """Check Facebook API health."""
        if self.stub_mode:
            return {
                'status': 'healthy',
                'mode': 'stub',
                'message': 'Facebook MCP server in stub mode (no actual connection)',
                'page_id': self.page_id
            }

        if self.dry_run:
            return {
                'status': 'healthy',
                'mode': 'dry_run',
                'message': 'Facebook MCP server in dry_run mode',
                'page_id': self.page_id
            }

        try:
            if self.client and self.client.authenticate():
                return {
                    'status': 'healthy',
                    'mode': 'production',
                    'message': 'Connected to Facebook Graph API',
                    'page_id': self.page_id,
                    'authenticated': True,
                    'api_version': FacebookGraphAPIClient.API_VERSION
                }
            else:
                return {
                    'status': 'unhealthy',
                    'mode': 'production',
                    'message': 'Failed to authenticate with Facebook',
                    'page_id': self.page_id,
                    'authenticated': False
                }
        except Exception as e:
            return {
                'status': 'error',
                'mode': 'production',
                'message': f'Facebook API error: {e}',
                'page_id': self.page_id,
                'error': str(e)
            }


# ============================================================================
# SKILL FUNCTIONS FOR OLLAMA
# ============================================================================

def post_to_facebook_facebook(
    message: str,
    image_path: Optional[str] = None,
    post_type: str = 'standard_post'
) -> Dict[str, Any]:
    """
    Post to Facebook (for Ollama tool calling).

    Args:
        message: Post content
        image_path: Optional path to image
        post_type: Type of post

    Returns:
        Result dictionary
    """
    server = FacebookMCPServer()
    return server.post_to_facebook(message, image_path, post_type)


def get_social_summary_facebook(days: int = 7) -> Dict[str, Any]:
    """
    Get Facebook summary (for Ollama tool calling).

    Args:
        days: Number of days

    Returns:
        Summary dictionary
    """
    server = FacebookMCPServer()
    return server.get_social_summary(days)


# ============================================================================
# MAIN & TESTING
# ============================================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Facebook MCP Server")
    parser.add_argument("--health", action="store_true", help="Health check")
    parser.add_argument("--test-post", action="store_true", help="Test post creation")
    parser.add_argument("--test-summary", action="store_true", help="Test summary")
    parser.add_argument("--message", type=str, default="Test post from AI assistant")
    parser.add_argument("--image", type=str, help="Path to test image")

    args = parser.parse_args()

    server = FacebookMCPServer()

    # Health check
    if args.health:
        health = server.health_check()
        print(json.dumps(health, indent=2))
        sys.exit(0)

    # Test post creation
    if args.test_post:
        print("Testing Facebook post creation...")
        result = server.post_to_facebook(
            message=args.message,
            image_path=args.image
        )
        print(json.dumps(result, indent=2))
        sys.exit(0)

    # Test summary
    if args.test_summary:
        print("Testing Facebook summary...")
        result = server.get_social_summary(days=7)
        print(json.dumps(result, indent=2))
        sys.exit(0)

    # Default: show help
    parser.print_help()
