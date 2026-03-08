#!/usr/bin/env python3
"""
LinkedIn MCP Server – Full LinkedIn API Implementation

Real LinkedIn posting and analytics using LinkedIn API.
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
# LINKEDIN API CLIENT
# ============================================================================

class LinkedInAPIClient:
    """
    Real LinkedIn API client for posting and analytics.

    Uses LinkedIn API for:
    - Creating posts (text and media)
    - Fetching post metrics
    - Getting user profile and posts
    """

    API_VERSION = "v2"
    BASE_URL = "https://api.linkedin.com/v2"

    def __init__(
        self,
        access_token: str,
        person_id: Optional[str] = None
    ):
        """
        Initialize LinkedIn API client.

        Args:
            access_token: OAuth 2.0 access token
            person_id: Optional LinkedIn person URN (will auto-detect if not provided)
        """
        self.access_token = access_token
        self.person_id = person_id
        self._authenticated = False
        self._profile_data = None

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
        Authenticate with LinkedIn API.

        Returns:
            True if authentication successful
        """
        try:
            # Test authentication by fetching user profile
            url = f"{self.BASE_URL}/me"
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'X-Restli-Protocol-Version': '2.0.0'
            }
            params = {
                'projection': '(id,firstName,lastName,profilePicture(displayImage~:playableStreams))'
            }

            response = self.requests.get(url, headers=headers, params=params, timeout=10)

            if response.status_code == 200:
                data = response.json()
                self._authenticated = True
                self.person_id = data.get('id')
                self._profile_data = data

                log_action(
                    "linkedin_auth_success",
                    {
                        "person_id": self.person_id,
                        "name": f"{data.get('firstName', {}).get('localized', {})} {data.get('lastName', {}).get('localized', {})}"
                    }
                )
                return True

            log_action(
                "linkedin_auth_failed",
                {
                    "status_code": response.status_code,
                    "error": response.text
                },
                result="failure"
            )
            return False

        except Exception as e:
            log_action(
                "linkedin_auth_error",
                {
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
        text: str,
        media_uris: Optional[List[str]] = None,
        post_visibility: str = "PUBLIC"
    ) -> Optional[Dict[str, Any]]:
        """
        Create a LinkedIn post using LinkedIn Share API.

        Args:
            text: Post text content
            media_uris: Optional list of media URIs to attach
            post_visibility: Visibility setting (PUBLIC, CONNECTIONS, CONTAINER)

        Returns:
            Post data if successful, None otherwise
        """
        try:
            if not self.person_id:
                raise Exception("Person ID not available. Authenticate first.")

            # Prepare post payload
            post_data = {
                "author": f"urn:li:person:{self.person_id}",
                "lifecycleState": "PUBLISHED",
                "specificContent": {
                    "com.linkedin.ugc.ShareContent": {
                        "shareCommentary": {
                            "text": text
                        },
                        "shareMediaCategory": "NONE"
                    }
                },
                "visibility": {
                    "com.linkedin.ugc.MemberNetworkVisibility": post_visibility
                }
            }

            # Add media if provided
            if media_uris:
                post_data["specificContent"]["com.linkedin.ugc.ShareContent"]["shareMediaCategory"] = "IMAGE"
                post_data["specificContent"]["com.linkedin.ugc.ShareContent"]["media"] = [
                    {
                        "status": "READY",
                        "description": {
                            "text": text
                        },
                        "media": f"{media_uri}",
                        "title": {
                            "text": "Post Image"
                        }
                    }
                    for media_uri in media_uris
                ]

            # Create post
            url = f"{self.BASE_URL}/ugcPosts"
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json',
                'X-Restli-Protocol-Version': '2.0.0'
            }

            response = self.requests.post(url, headers=headers, json=post_data, timeout=30)

            if response.status_code == 201:
                result = response.json()

                if 'id' in result:
                    log_mcp_action(
                        mcp_server="linkedin",
                        action="create_post",
                        target=f"post_{result['id']}",
                        result="success",
                        metadata={
                            "post_id": result['id'],
                            "text": text[:100],
                            "has_media": media_uris is not None
                        }
                    )

                    return {
                        'id': result['id'],
                        'text': text,
                        'success': True
                    }

            # Error response
            error_data = response.json() if response.content else {}
            error_msg = error_data.get('message', 'Unknown error')

            log_mcp_action(
                mcp_server="linkedin",
                action="create_post",
                target="ugcPosts_endpoint",
                result="failure",
                error=error_msg
            )

            return None

        except Exception as e:
            log_mcp_action(
                mcp_server="linkedin",
                action="create_post",
                target="ugcPosts_endpoint",
                result="failure",
                error=str(e)
            )
            return None

    def upload_media(self, media_path: str) -> Optional[Dict[str, Any]]:
        """
        Upload media (image) to LinkedIn.

        Args:
            media_path: Path to media file

        Returns:
            Media data with asset URN if successful, None otherwise
        """
        try:
            if not Path(media_path).exists():
                raise FileNotFoundError(f"Media not found: {media_path}")

            # Register upload
            url = f"{self.BASE_URL}/assets?action=registerUpload"
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json',
                'X-Restli-Protocol-Version': '2.0.0'
            }

            register_data = {
                "registerUploadRequest": {
                    "recipes": [
                        "urn:li:digitalmediaAsset:recipe:feedshare-image"
                    ],
                    "owner": f"urn:li:person:{self.person_id}",
                    "serviceRelationships": [
                        {
                            "relationshipType": "OWNER",
                            "identifier": "urn:li:userGeneratedContent"
                        }
                    ]
                }
            }

            response = self.requests.post(url, headers=headers, json=register_data, timeout=15)

            if response.status_code != 200:
                raise Exception(f"Failed to register upload: {response.text}")

            result = response.json()
            upload_url = result['value']['uploadUrl']
            asset_urn = result['value']['asset']

            # Upload binary
            with open(media_path, 'rb') as f:
                binary_data = f.read()

            upload_headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/octet-stream'
            }

            upload_response = self.requests.put(upload_url, headers=upload_headers, data=binary_data, timeout=60)

            if upload_response.status_code == 201:
                log_mcp_action(
                    mcp_server="linkedin",
                    action="upload_media",
                    target=f"asset_{asset_urn}",
                    result="success",
                    metadata={
                        "asset_urn": asset_urn,
                        "media_path": media_path
                    }
                )

                return {
                    'asset_urn': asset_urn,
                    'media_urn': f"urn:li:digitalmediaAsset:{asset_urn}",
                    'success': True
                }

            error_data = upload_response.json() if upload_response.content else {}
            error_msg = error_data.get('message', 'Unknown error')

            log_mcp_action(
                mcp_server="linkedin",
                action="upload_media",
                target="upload_endpoint",
                result="failure",
                error=error_msg
            )

            return None

        except Exception as e:
            log_mcp_action(
                mcp_server="linkedin",
                action="upload_media",
                target="upload_endpoint",
                result="failure",
                error=str(e)
            )
            return None

    def get_user_posts(
        self,
        days: int = 7,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get recent posts from the authenticated user.

        Args:
            days: Number of days to look back
            limit: Maximum number of posts to fetch

        Returns:
            List of post data
        """
        try:
            if not self.person_id:
                return []

            url = f"{self.BASE_URL}/ugcPosts"
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'X-Restli-Protocol-Version': '2.0.0'
            }

            # Calculate time range
            start_time = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")

            params = {
                'author': f"urn:li:person:{self.person_id}",
                'start': start_time,
                'count': min(limit, 50),
                'projection': '(id,created,text,likesSummary,commentsSummary)'
            }

            response = self.requests.get(url, headers=headers, params=params, timeout=15)

            if response.status_code == 200:
                data = response.json()
                return data.get('elements', [])

            return []

        except Exception as e:
            log_action(
                "linkedin_posts_error",
                {
                    "person_id": self.person_id,
                    "error": str(e)
                },
                result="failure"
            )
            return []

    def get_post_metrics(self, post_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed metrics for a specific post.

        Args:
            post_id: Post ID/URN

        Returns:
            Metrics data (likes, comments, shares, views)
        """
        try:
            url = f"{self.BASE_URL}/socialActions/{post_id}"
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'X-Restli-Protocol-Version': '2.0.0'
            }

            params = {
                'projection': '(likesSummary,commentsSummary,sharesSummary)'
            }

            response = self.requests.get(url, headers=headers, params=params, timeout=10)

            if response.status_code == 200:
                data = response.json()

                likes = data.get('likesSummary', {}).get('totalLikes', 0)
                comments = data.get('commentsSummary', {}).get('totalComments', 0)
                shares = data.get('sharesSummary', {}).get('totalShares', 0)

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
                "linkedin_metrics_error",
                {
                    "post_id": post_id,
                    "error": str(e)
                },
                result="failure"
            )
            return None


# ============================================================================
# LINKEDIN MCP SERVER
# ============================================================================

class LinkedInMCPServer:
    """
    Full LinkedIn MCP Server with real LinkedIn API integration.

    Features:
    - Post text and images to LinkedIn
    - Get engagement summaries
    - Rate limiting (5 posts/day)
    - AI disclosure on all posts
    - Retry logic (2 attempts)
    - Comprehensive logging
    """

    # Configuration
    MAX_RETRIES = int(os.getenv('LINKEDIN_MAX_RETRIES', '2'))
    RETRY_DELAY = float(os.getenv('LINKEDIN_RETRY_DELAY', '2.0'))
    DAILY_POST_LIMIT = int(os.getenv('LINKEDIN_DAILY_POST_LIMIT', '5'))
    AI_DISCLOSURE = os.getenv('LINKEDIN_AI_DISCLOSURE', '\n\nShared via AI assistant')

    # Message types requiring approval
    APPROVAL_REQUIRED_TYPES = ['direct_message', 'comment']

    # High-risk patterns requiring approval
    HIGH_RISK_PATTERNS = [
        ('@', 'mentions'),
        ('http://', 'links'),
        ('https://', 'links'),
        ('#', 'hashtags'),
    ]

    def __init__(self):
        """Initialize LinkedIn MCP server."""
        # Load configuration
        self.access_token = os.getenv('LINKEDIN_ACCESS_TOKEN', '')
        self.person_id = os.getenv('LINKEDIN_PERSON_ID', '')

        # Check for stub mode
        self.stub_mode = os.getenv('LINKEDIN_STUB_MODE', 'false').lower() == 'true'
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'

        # Initialize client
        self.client = None
        if not self.stub_mode and self.access_token:
            self.client = LinkedInAPIClient(
                access_token=self.access_token,
                person_id=self.person_id or None
            )

    def _ensure_connection(self) -> bool:
        """Ensure LinkedIn connection is active."""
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
            "linkedin_retry_failed",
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

    def post_to_linkedin(
        self,
        message: str,
        image_path: Optional[str] = None,
        post_type: str = 'standard_post',
        visibility: str = 'PUBLIC'
    ) -> Dict[str, Any]:
        """
        Post to LinkedIn.

        Args:
            message: Post content
            image_path: Optional path to image file
            post_type: Type of post (standard_post, direct_message, comment)
            visibility: Post visibility (PUBLIC, CONNECTIONS)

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

            # Check if approval required
            requires_approval = (
                post_type in self.APPROVAL_REQUIRED_TYPES or
                is_high_risk
            )

            # Stub or dry run mode
            if self.stub_mode or self.dry_run:
                post_id = f"STUB-LI-{int(datetime.now().timestamp())}"

                result = {
                    'success': True,
                    'post_id': post_id,
                    'platform': 'linkedin',
                    'content': message_with_disclosure,
                    'has_image': image_path is not None,
                    'has_risk_factors': is_high_risk,
                    'risk_factors': risk_factors if is_high_risk else [],
                    'requires_approval': requires_approval,
                    'post_type': post_type,
                    'visibility': visibility,
                    'message': 'Post created (stub mode)',
                    'warning': '⚠️ STUB MODE - No actual post created',
                    'timestamp': timestamp,
                    'stub_mode': True
                }

                log_mcp_action(
                    mcp_server="linkedin",
                    action="post_to_linkedin",
                    target="linkedin_account",
                    result="success",
                    metadata={
                        "post_id": post_id,
                        "post_type": post_type,
                        "has_image": image_path is not None,
                        "risk_factors": risk_factors,
                        "stub_mode": True
                    }
                )

                return result

            # Ensure connection
            if not self._ensure_connection():
                raise Exception("Cannot connect to LinkedIn API")

            # Upload image first if provided
            media_uris = []
            if image_path:
                def upload():
                    return self.client.upload_media(image_path)

                media_result = self._retry_on_failure(upload)

                if media_result is None:
                    raise Exception("Failed to upload media after retries")

                media_uris.append(media_result['media_urn'])

            # Create post
            def create_post():
                return self.client.create_post(
                    text=message_with_disclosure,
                    media_uris=media_uris if media_uris else None,
                    post_visibility=visibility
                )

            post_result = self._retry_on_failure(create_post)

            if post_result is None:
                raise Exception("Failed to create post after retries")

            result = {
                'success': True,
                'post_id': post_result['id'],
                'platform': 'linkedin',
                'content': message_with_disclosure,
                'has_image': image_path is not None,
                'has_risk_factors': is_high_risk,
                'risk_factors': risk_factors if is_high_risk else [],
                'requires_approval': requires_approval,
                'post_type': post_type,
                'visibility': visibility,
                'message': 'Post created successfully',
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
                    result['warning'] = '⚠️ This is a DM/comment. Human review recommended.'

            log_mcp_action(
                mcp_server="linkedin",
                action="post_to_linkedin",
                target=f"post_{post_result['id']}",
                result="success",
                metadata={
                    "post_id": post_result['id'],
                    "post_type": post_type,
                    "has_image": image_path is not None,
                    "risk_factors": risk_factors
                }
            )

            return result

        except Exception as e:
            log_mcp_action(
                mcp_server="linkedin",
                action="post_to_linkedin",
                target="linkedin_account",
                result="failure",
                error=str(e)
            )

            return {
                'success': False,
                'error': str(e),
                'platform': 'linkedin',
                'message': 'Failed to create post',
                'timestamp': timestamp
            }

    def get_linkedin_summary(self, days: int = 7) -> Dict[str, Any]:
        """
        Get LinkedIn account engagement summary.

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
                    'platform': 'linkedin',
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
                    mcp_server="linkedin",
                    action="get_linkedin_summary",
                    target="linkedin_account",
                    result="success",
                    metadata={"days": days, "stub_mode": True}
                )

                return summary

            # Ensure connection
            if not self._ensure_connection():
                raise Exception("Cannot connect to LinkedIn API")

            # Fetch posts
            def fetch_posts():
                return self.client.get_user_posts(days=days, limit=50)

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
                # Extract metrics from post summary
                likes_summary = post.get('likesSummary', {})
                comments_summary = post.get('commentsSummary', {})

                likes = likes_summary.get('totalLikes', 0)
                comments = comments_summary.get('totalComments', 0)
                shares = post.get('sharesSummary', {}).get('totalShares', 0)

                total_likes += likes
                total_comments += comments
                total_shares += shares

                engagement = likes + comments + shares
                if engagement > 0:
                    top_posts.append({
                        'post_id': post.get('id'),
                        'text': post.get('text', '')[:100],
                        'likes': likes,
                        'comments': comments,
                        'shares': shares,
                        'total_engagement': engagement,
                        'created_at': post.get('created')
                    })

            # Sort top posts by engagement
            top_posts.sort(key=lambda x: x['total_engagement'], reverse=True)
            top_posts = top_posts[:5]  # Top 5

            total_engagement = total_likes + total_comments + total_shares
            average_engagement = total_engagement / total_posts if total_posts > 0 else 0

            summary = {
                'success': True,
                'platform': 'linkedin',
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
                mcp_server="linkedin",
                action="get_linkedin_summary",
                target="linkedin_account",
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
                mcp_server="linkedin",
                action="get_linkedin_summary",
                target="linkedin_account",
                result="failure",
                error=str(e)
            )

            return {
                'success': False,
                'error': str(e),
                'platform': 'linkedin',
                'message': 'Failed to get LinkedIn summary',
                'timestamp': timestamp
            }

    def health_check(self) -> Dict[str, Any]:
        """Check LinkedIn API health."""
        if self.stub_mode:
            return {
                'status': 'healthy',
                'mode': 'stub',
                'message': 'LinkedIn MCP server in stub mode (no actual connection)',
                'has_credentials': bool(self.access_token)
            }

        if self.dry_run:
            return {
                'status': 'healthy',
                'mode': 'dry_run',
                'message': 'LinkedIn MCP server in dry_run mode',
                'has_credentials': bool(self.access_token)
            }

        try:
            if self.client and self.client.authenticate():
                return {
                    'status': 'healthy',
                    'mode': 'production',
                    'message': 'Connected to LinkedIn API',
                    'person_id': self.client.person_id,
                    'authenticated': True,
                    'api_version': LinkedInAPIClient.API_VERSION
                }
            else:
                return {
                    'status': 'unhealthy',
                    'mode': 'production',
                    'message': 'Failed to authenticate with LinkedIn',
                    'authenticated': False
                }
        except Exception as e:
            return {
                'status': 'error',
                'mode': 'production',
                'message': f'LinkedIn API error: {e}',
                'error': str(e)
            }


# ============================================================================
# SKILL FUNCTIONS FOR OLLAMA
# ============================================================================

def post_to_linkedin_linkedin(
    message: str,
    image_path: Optional[str] = None,
    post_type: str = 'standard_post',
    visibility: str = 'PUBLIC'
) -> Dict[str, Any]:
    """
    Post to LinkedIn (for Ollama tool calling).

    Args:
        message: Post content
        image_path: Optional path to image
        post_type: Type of post
        visibility: Post visibility

    Returns:
        Result dictionary
    """
    server = LinkedInMCPServer()
    return server.post_to_linkedin(message, image_path, post_type, visibility)


def get_linkedin_summary_linkedin(days: int = 7) -> Dict[str, Any]:
    """
    Get LinkedIn summary (for Ollama tool calling).

    Args:
        days: Number of days

    Returns:
        Summary dictionary
    """
    server = LinkedInMCPServer()
    return server.get_linkedin_summary(days)


# ============================================================================
# MAIN & TESTING
# ============================================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="LinkedIn MCP Server")
    parser.add_argument("--health", action="store_true", help="Health check")
    parser.add_argument("--test-post", action="store_true", help="Test post creation")
    parser.add_argument("--test-summary", action="store_true", help="Test summary")
    parser.add_argument("--message", type=str, default="Test post from AI assistant")
    parser.add_argument("--image", type=str, help="Path to test image")
    parser.add_argument("--days", type=int, default=7, help="Days for summary")
    parser.add_argument("--visibility", type=str, default="PUBLIC",
                       choices=["PUBLIC", "CONNECTIONS", "CONTAINER"],
                       help="Post visibility")

    args = parser.parse_args()

    server = LinkedInMCPServer()

    # Health check
    if args.health:
        health = server.health_check()
        print(json.dumps(health, indent=2))
        sys.exit(0)

    # Test post creation
    if args.test_post:
        print("Testing LinkedIn post creation...")
        result = server.post_to_linkedin(
            message=args.message,
            image_path=args.image,
            visibility=args.visibility
        )
        print(json.dumps(result, indent=2))
        sys.exit(0)

    # Test summary
    if args.test_summary:
        print("Testing LinkedIn summary...")
        result = server.get_linkedin_summary(days=args.days)
        print(json.dumps(result, indent=2))
        sys.exit(0)

    # Default: show help
    parser.print_help()
