#!/usr/bin/env python3
"""
LinkedIn MCP Server – Silver Tier

Model Context Protocol (MCP) server for posting content to LinkedIn.

⚠️ IMPORTANT WARNING:
Automated posting to LinkedIn may violate LinkedIn's Terms of Service.
This implementation uses browser automation with Playwright.

ALTERNATIVES RECOMMENDED FOR PRODUCTION:
- LinkedIn Marketing API (official API)
- LinkedIn Developer Platform
- Approved social media management tools

USE THIS RESPONSIBLY:
- Only post content you have rights to post
- Respect rate limits and posting frequency
- Ensure all content complies with LinkedIn's guidelines
- Consider human review before posting (HITL integration provided)
"""

import os
import sys
import time
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from playwright.sync_api import sync_playwright, Browser, Page
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

from .config import LinkedInConfig   # dot (.) add karo


class LinkedInMCPServer:
    """
    LinkedIn MCP Server – posts content to LinkedIn after HITL approval.

    Methods:
    - post_to_linkedin(payload): Post content to LinkedIn feed
    - validate_payload(payload): Validate post data
    - health_check(): Check browser availability
    """

    def __init__(self):
        """Initialize the LinkedIn MCP server."""
        # Check for DRY_RUN mode (skip Playwright requirement)
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'

        # Only require Playwright if NOT in dry_run mode
        if not self.dry_run and not PLAYWRIGHT_AVAILABLE:
            raise ImportError(
                "Playwright is not installed.\n"
                "Install: pip install playwright\n"
                "Then run: playwright install chromium\n"
                "Or set DRY_RUN=true in .env for testing"
            )

        self.config = LinkedInConfig()
        self.linkedin_config = self.config.get_config()

    def post_to_linkedin(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Post content to LinkedIn.

        Args:
            payload: Dictionary containing:
                - post_text: Main post content (required)
                - image_path: Path to image to attach (optional)
                - hashtags: List of hashtags (optional)

        Returns:
            Dictionary with:
                - success: True/False
                - message: Status message
                - post_id: Unique post ID
                - timestamp: Post timestamp
                - url: LinkedIn post URL (if successful)
                - error: Error details (if failed)
        """
        post_id = f"LINKEDIN-POST-{int(time.time())}"
        timestamp = datetime.now().isoformat()

        # DRY_RUN mode - just log, don't actually post
        if self.dry_run:
            return {
                'success': True,
                'post_id': post_id,
                'timestamp': timestamp,
                'message': '[DRY-RUN] Would post to LinkedIn',
                'url': None,
                'dry_run': True
            }

        try:
            # Validate payload
            validation_result = self.validate_payload(payload)
            if not validation_result['valid']:
                return {
                    'success': False,
                    'post_id': post_id,
                    'timestamp': timestamp,
                    'error': validation_result['error']
                }

            # Extract post parameters
            post_text = payload['post_text']
            image_path = payload.get('image_path')
            hashtags = payload.get('hashtags', [])

            # Post via browser automation
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=self.linkedin_config['headless'])

                try:
                    # Create new browser context
                    context = browser.new_context()

                    # Navigate to LinkedIn
                    page = context.new_page()
                    page.goto('https://www.linkedin.com', timeout=self.linkedin_config['timeout'] * 1000)

                    # Login
                    self._login(page)

                    # Navigate to home/feed
                    page.goto('https://www.linkedin.com/feed/', timeout=self.linkedin_config['timeout'] * 1000)
                    page.wait_for_timeout(2000)  # Wait for page to load

                    # Click "Start a post" button
                    post_button = page.locator('button[aria-label*="Start a post"], button[aria-label*="Create a post"]').first
                    post_button.click()
                    page.wait_for_timeout(1000)

                    # Type post content
                    text_box = page.locator('div[contenteditable="true"][role="textbox"]').first
                    text_box.fill(post_text)
                    page.wait_for_timeout(500)

                    # Add hashtags if provided
                    if hashtags:
                        hashtag_text = ' '.join(hashtags)
                        text_box.fill(post_text + '\n\n' + hashtag_text)
                        page.wait_for_timeout(500)

                    # Add image if provided
                    if image_path:
                        self._attach_image(page, Path(image_path))

                    # Click post button
                    post_submit = page.locator('button[aria-label*="Post"], button:has-text("Post")').first
                    post_submit.click()
                    page.wait_for_timeout(3000)  # Wait for post to submit

                    # Get post URL
                    page.wait_for_timeout(2000)
                    current_url = page.url

                    # Success response
                    return {
                        'success': True,
                        'post_id': post_id,
                        'timestamp': timestamp,
                        'url': current_url,
                        'message': 'LinkedIn post created successfully'
                    }

                finally:
                    browser.close()

        except Exception as e:
            return {
                'success': False,
                'post_id': post_id,
                'timestamp': timestamp,
                'error': f'LinkedIn posting error: {str(e)}'
            }

    def _login(self, page: 'Page'):
        """Login to LinkedIn."""
        # Navigate to login
        page.goto('https://www.linkedin.com/login', timeout=self.linkedin_config['timeout'] * 1000)

        # Enter credentials
        page.fill('input[name="session_key"]', self.linkedin_config['email'])
        page.fill('input[name="session_password"]', self.linkedin_config['password'])

        # Click sign in
        page.click('button[type="submit"]')

        # Wait for navigation
        page.wait_for_url('**/feed/**', timeout=self.linkedin_config['timeout'] * 1000)

    def _attach_image(self, page: 'Page', image_path: Path):
        """Attach image to LinkedIn post."""
        # Look for file input
        file_input = page.locator('input[type="file"]').first

        if file_input.count() > 0:
            file_input.set_input_files(str(image_path))
            page.wait_for_timeout(2000)  # Wait for upload
        else:
            raise Exception("Could not find file input for image attachment")

    def validate_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Validate LinkedIn post payload."""
        # Check required fields
        if 'post_text' not in payload or not payload['post_text']:
            return {
                'valid': False,
                'error': 'Missing required field: post_text'
            }

        # Check post text length (LinkedIn max is 3000 characters)
        post_text = payload['post_text']
        if len(post_text) > 3000:
            return {
                'valid': False,
                'error': f'Post text too long: {len(post_text)} characters (max: 3000)'
            }

        # Check image if provided
        if 'image_path' in payload and payload['image_path']:
            image_path = Path(payload['image_path'])
            if not image_path.exists():
                return {
                    'valid': False,
                    'error': f'Image not found: {payload["image_path"]}'
                }

        return {'valid': True}

    def health_check(self) -> Dict[str, Any]:
        """Check if browser and dependencies are available."""
        return {
            'healthy': PLAYWRIGHT_AVAILABLE,
            'playwright_installed': PLAYWRIGHT_AVAILABLE,
            'linkedin_configured': self.config.is_configured(),
            'message': 'LinkedIn MCP server ready' if PLAYWRIGHT_AVAILABLE else 'Playwright not installed'
        }


# ============================================================================
# MCP SERVER INTERFACE
# ============================================================================
def handle_mcp_request(request: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle MCP server request.

    Args:
        request: Dictionary with:
            - method: 'post_to_linkedin' or 'health_check'
            - params: Method parameters

    Returns:
        Response dictionary
    """
    server = LinkedInMCPServer()

    method = request.get('method')
    params = request.get('params', {})

    if method == 'post_to_linkedin':
        return server.post_to_linkedin(params)

    elif method == 'health_check':
        return server.health_check()

    else:
        return {
            'error': f'Unknown method: {method}',
            'available_methods': ['post_to_linkedin', 'health_check']
        }


# ============================================================================
# FOR TESTING: Run server directly
# ============================================================================
if __name__ == "__main__":
    import sys

    print("LinkedIn MCP Server – Test Mode")
    print("=" * 70)
    print()

    # Check Playwright
    if not PLAYWRIGHT_AVAILABLE:
        print("❌ Playwright not installed")
        print()
        print("To install:")
        print("  pip install playwright")
        print("  playwright install chromium")
        sys.exit(1)

    print("✅ Playwright installed")
    print()

    # Test configuration
    print("[1/2] Testing configuration...")
    try:
        from config import LinkedInConfig
        config = LinkedInConfig()
        print("✅ Configuration loaded")
        print(f"   Email: {config._mask_email(config.linkedin_email)}")
    except Exception as e:
        print(f"❌ Configuration failed: {e}")
        sys.exit(1)

    # Test health check
    print()
    print("[2/2] Testing server health...")
    try:
        server = LinkedInMCPServer()
        health = server.health_check()
        if health['healthy']:
            print("✅ Server healthy")
        else:
            print(f"⚠️ Server health check returned issues")
    except Exception as e:
        print(f"❌ Server health check failed: {e}")
        sys.exit(1)

    print()
    print("=" * 70)
    print("LinkedIn MCP Server is ready!")
    print()
    print("⚠️ IMPORTANT WARNINGS:")
    print("  1. Automated posting may violate LinkedIn's Terms of Service")
    print("  2. Use only for legitimate business purposes")
    print("  3. Always review content before posting (HITL is built-in)")
    print("  4. Respect rate limits and posting frequency")
    print()
    print("Usage:")
    print("  from mcp_servers.linkedin_mcp.server import LinkedInMCPServer")
    print("  server = LinkedInMCPServer()")
    print("  result = server.post_to_linkedin(payload)")
    print()
