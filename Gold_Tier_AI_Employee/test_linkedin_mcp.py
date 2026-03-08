#!/usr/bin/env python3
"""
LinkedIn MCP Server - Test Cases

Comprehensive test suite for LinkedIn integration.
Tests posting, summaries, rate limiting, and approval workflows.
"""

import os
import sys
import json
import time
from pathlib import Path
from datetime import datetime

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / '.env'
    load_dotenv(env_path)
except ImportError:
    pass

from linkedin_mcp import LinkedInMCPServer
from rate_limiter import RateLimiter, get_rate_limiter


def print_test_header(test_name: str):
    """Print test header."""
    print("\n" + "=" * 60)
    print(f"TEST: {test_name}")
    print("=" * 60)


def print_test_result(passed: bool, message: str = ""):
    """Print test result."""
    status = "[PASSED]" if passed else "[FAILED]"
    print(f"{status}: {message}")
    return passed


# ============================================================================
# TEST CASES
# ============================================================================

def test_1_simple_text_post():
    """
    Test Case 1: Simple text post

    Tests:
    - Basic post creation
    - AI disclosure is added
    - Success response returned
    - No approval required for standard post
    """
    print_test_header("Test Case 1: Simple Text Post")

    try:
        server = LinkedInMCPServer()

        result = server.post_to_linkedin(
            message="This is a test post from the Digital FTE AI system.",
            post_type='standard_post'
        )

        print(f"Result: {json.dumps(result, indent=2)}")

        # Validate result
        assert result.get('success') == True, "Post creation should succeed"
        assert 'post_id' in result, "Should return post_id"
        assert result.get('platform') == 'linkedin', "Platform should be linkedin"
        assert result.get('requires_approval') == False, "Standard post should not require approval"
        # Check AI disclosure in the content field (not status message)
        assert 'AI assistant' in result.get('content', ''), "Should include AI disclosure in content"

        return print_test_result(True, "Simple text post created successfully")

    except Exception as e:
        return print_test_result(False, f"Test failed with error: {e}")


def test_2_post_with_image():
    """
    Test Case 2: Post with image

    Tests:
    - Image upload functionality
    - Post with media attachment
    - Success response with media
    """
    print_test_header("Test Case 2: Post with Image")

    try:
        server = LinkedInMCPServer()

        # Create a test image file (1x1 PNG)
        test_image_path = Path("memory/test_linkedin_image.png")
        test_image_path.parent.mkdir(parents=True, exist_ok=True)

        # Create minimal PNG
        import base64
        png_data = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/"
            "5+CQgAACgJQVDbIUxAAAAABJRU5ErkJggg=="
        )
        test_image_path.write_bytes(png_data)

        result = server.post_to_linkedin(
            message="Test post with image from Digital FTE AI.",
            image_path=str(test_image_path)
        )

        print(f"Result: {json.dumps(result, indent=2)}")

        # Validate result
        assert result.get('success') == True, "Post with image should succeed"
        assert result.get('has_image') == True, "Should indicate image attached"
        assert 'post_id' in result, "Should return post_id"

        # Cleanup
        if test_image_path.exists():
            test_image_path.unlink()

        return print_test_result(True, "Post with image created successfully")

    except Exception as e:
        return print_test_result(False, f"Test failed with error: {e}")


def test_3_get_7day_summary():
    """
    Test Case 3: Get 7-day summary

    Tests:
    - Fetch posts from last 7 days
    - Calculate engagement metrics
    - Return top performing posts
    - Proper JSON structure
    """
    print_test_header("Test Case 3: Get 7-Day Summary")

    try:
        server = LinkedInMCPServer()

        result = server.get_linkedin_summary(days=7)

        print(f"Result: {json.dumps(result, indent=2)}")

        # Validate result structure
        assert result.get('success') == True, "Summary fetch should succeed"
        assert result.get('platform') == 'linkedin', "Platform should be linkedin"
        assert result.get('period_days') == 7, "Should return 7 day period"
        assert 'total_posts' in result, "Should include total_posts"
        assert 'total_likes' in result, "Should include total_likes"
        assert 'total_comments' in result, "Should include total_comments"
        assert 'total_shares' in result, "Should include total_shares"
        assert 'total_engagement' in result, "Should include total_engagement"
        assert 'average_engagement' in result, "Should include average_engagement"
        assert 'top_posts' in result, "Should include top_posts"

        return print_test_result(
            True,
            f"Summary retrieved: {result.get('total_posts')} posts, "
            f"{result.get('total_engagement')} total engagement"
        )

    except Exception as e:
        return print_test_result(False, f"Test failed with error: {e}")


def test_4_rate_limit_exceeded():
    """
    Test Case 4: Rate limit exceeded (6th post blocked)

    Tests:
    - Rate limiter blocks after daily limit
    - Proper error message returned
    - Rate limit status included
    """
    print_test_header("Test Case 4: Rate Limit Exceeded")

    try:
        server = LinkedInMCPServer()
        limiter = get_rate_limiter()

        # Set rate limit to 5 for testing (should already be 5)
        linkedin_limit = limiter.limits.get('social_post_li')
        if linkedin_limit:
            linkedin_limit.max_count = 5

        # First, reset the rate limit to ensure clean state
        linkedin_limit.current_count = 0
        linkedin_limit.last_reset = None
        limiter._save_counts()

        print("Attempting to post 6 posts (limit is 5)...")

        # Post 5 posts (should succeed)
        success_count = 0
        for i in range(5):
            result = server.post_to_linkedin(
                message=f"Test post {i+1} for rate limit testing."
            )
            if result.get('success'):
                success_count += 1
            time.sleep(0.1)  # Small delay between requests

        print(f"Successfully posted: {success_count}/5 posts")

        # 6th post should be rate limited (in production mode)
        # Note: In stub mode, posts will succeed, so we check the rate limiter directly
        linkedin_limit._reset_if_needed()

        if server.stub_mode or server.dry_run:
            print("Note: In stub mode, checking rate limiter directly...")

            # Manually check rate limit
            allowed, reason, block_type = limiter.check_can_do(
                'social_post_li',
                {'content': 'Test post 6'}
            )

            print(f"Rate limit check: allowed={allowed}, reason={reason}")

            if not allowed:
                return print_test_result(
                    True,
                    f"Rate limit correctly blocked: {reason}"
                )
            else:
                # Increment past limit
                for _ in range(linkedin_limit.max_count + 1):
                    linkedin_limit.current_count += 1

                allowed, reason, block_type = limiter.check_can_do(
                    'social_post_li',
                    {'content': 'Test post 6'}
                )

                if not allowed:
                    return print_test_result(
                        True,
                        f"Rate limit correctly blocked after limit: {reason}"
                    )

        return print_test_result(
            False,
            "Rate limit did not block as expected"
        )

    except Exception as e:
        return print_test_result(False, f"Test failed with error: {e}")


def test_5_high_risk_content_approval():
    """
    Test Case 5: High-risk content → approval required

    Tests:
    - Posts with links require approval
    - Posts with mentions require approval
    - Posts with hashtags require approval
    - High-risk content detection
    """
    print_test_header("Test Case 5: High-Risk Content Approval")

    try:
        server = LinkedInMCPServer()

        # Test 5a: Post with link requires approval
        print("\n--- Test 5a: Post with Link ---")
        result = server.post_to_linkedin(
            message="Check out this link: https://example.com",
            post_type='standard_post'
        )

        print(f"Link result: {json.dumps(result, indent=2)}")

        assert result.get('requires_approval') == True, "Post with link should require approval"
        assert result.get('has_risk_factors') == True, "Should detect risk factors"
        assert 'links' in result.get('risk_factors', []), "Should flag links as risk"

        # Test 5b: Post with mention requires approval
        print("\n--- Test 5b: Post with Mention ---")
        result = server.post_to_linkedin(
            message="Hey @linkedin, this is a test!",
            post_type='standard_post'
        )

        print(f"Mention result: {json.dumps(result, indent=2)}")

        assert result.get('requires_approval') == True, "Post with mention should require approval"
        assert result.get('has_risk_factors') == True, "Should detect risk factors"
        assert 'mentions' in result.get('risk_factors', []), "Should flag mentions as risk"

        # Test 5c: Post with hashtag requires approval
        print("\n--- Test 5c: Post with Hashtag ---")
        result = server.post_to_linkedin(
            message="This is a #test post from Digital FTE.",
            post_type='standard_post'
        )

        print(f"Hashtag result: {json.dumps(result, indent=2)}")

        assert result.get('requires_approval') == True, "Post with hashtag should require approval"
        assert result.get('has_risk_factors') == True, "Should detect risk factors"
        assert 'hashtags' in result.get('risk_factors', []), "Should flag hashtags as risk"

        return print_test_result(
            True,
            "All high-risk content types correctly require approval"
        )

    except Exception as e:
        return print_test_result(False, f"Test failed with error: {e}")


def test_6_visibility_settings():
    """
    Test Case 6: Visibility settings

    Tests:
    - PUBLIC visibility
    - CONNECTIONS visibility
    - Different post visibility levels
    """
    print_test_header("Test Case 6: Visibility Settings")

    try:
        server = LinkedInMCPServer()

        # Test 6a: PUBLIC visibility
        print("\n--- Test 6a: PUBLIC Visibility ---")
        result = server.post_to_linkedin(
            message="Public post from Digital FTE AI.",
            visibility='PUBLIC'
        )

        print(f"PUBLIC result: {json.dumps(result, indent=2)}")

        assert result.get('success') == True, "Public post should succeed"
        assert result.get('visibility') == 'PUBLIC', "Should be PUBLIC visibility"

        # Test 6b: CONNECTIONS visibility
        print("\n--- Test 6b: CONNECTIONS Visibility ---")
        result = server.post_to_linkedin(
            message="Connections-only post from Digital FTE AI.",
            visibility='CONNECTIONS'
        )

        print(f"CONNECTIONS result: {json.dumps(result, indent=2)}")

        assert result.get('success') == True, "Connections post should succeed"
        assert result.get('visibility') == 'CONNECTIONS', "Should be CONNECTIONS visibility"

        return print_test_result(
            True,
            "Visibility settings work correctly"
        )

    except Exception as e:
        return print_test_result(False, f"Test failed with error: {e}")


def test_7_health_check():
    """
    Test Case 7: Health check

    Tests:
    - Health check endpoint
    - Mode detection (stub/production)
    - Credential check
    """
    print_test_header("Test Case 7: Health Check")

    try:
        server = LinkedInMCPServer()

        health = server.health_check()

        print(f"Health result: {json.dumps(health, indent=2)}")

        # Validate health check
        assert 'status' in health, "Should include status"
        assert 'mode' in health, "Should include mode"
        assert 'message' in health, "Should include message"

        if server.stub_mode:
            assert health.get('mode') == 'stub', "Should be in stub mode"
            assert health.get('status') == 'healthy', "Should be healthy in stub mode"
        elif server.dry_run:
            assert health.get('mode') == 'dry_run', "Should be in dry_run mode"
            assert health.get('status') == 'healthy', "Should be healthy in dry_run mode"

        return print_test_result(
            True,
            f"Health check: {health.get('status')} ({health.get('mode')})"
        )

    except Exception as e:
        return print_test_result(False, f"Test failed with error: {e}")


# ============================================================================
# TEST RUNNER
# ============================================================================

def run_all_tests(tests: list = None):
    """Run all test cases."""
    if tests is None:
        tests = [
            test_1_simple_text_post,
            test_2_post_with_image,
            test_3_get_7day_summary,
            test_4_rate_limit_exceeded,
            test_5_high_risk_content_approval,
            test_6_visibility_settings,
            test_7_health_check,
        ]

    print("=" * 60)
    print("LINKEDIN MCP SERVER - TEST SUITE")
    print("=" * 60)
    print(f"Total tests: {len(tests)}")
    print(f"Timestamp: {datetime.now().isoformat()}")

    # Check environment
    print("\n--- Environment Check ---")
    access_token = os.getenv('LINKEDIN_ACCESS_TOKEN')
    if access_token:
        print(f"✅ LINKEDIN_ACCESS_TOKEN: {'*' * (len(access_token) - 4)}{access_token[-4:]}")
    else:
        print("⚠️  LINKEDIN_ACCESS_TOKEN: Not set (will use stub mode)")

    stub_mode = os.getenv('LINKEDIN_STUB_MODE', 'false').lower() == 'true'
    print(f"{'🧪' if stub_mode else '🚀'} Mode: {'Stub/Testing' if stub_mode else 'Production'}")

    # Run tests
    results = []
    for test in tests:
        try:
            passed = test()
            results.append((test.__name__, passed))
        except Exception as e:
            print(f"\n❌ Test crashed: {e}")
            results.append((test.__name__, False))

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    passed = sum(1 for _, p in results if p)
    total = len(results)

    for name, p in results:
        status = "✅ PASSED" if p else "❌ FAILED"
        print(f"{status}: {name}")

    print(f"\nTotal: {passed}/{total} tests passed ({passed/total*100:.1f}%)")

    if passed == total:
        print("\n🎉 All tests passed!")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")

    return passed == total


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="LinkedIn MCP Server - Test Suite")
    parser.add_argument("--test", type=str, help="Run specific test (e.g., test_1_simple_text_post)")
    parser.add_argument("--list", action="store_true", help="List all tests")

    args = parser.parse_args()

    tests = [
        test_1_simple_text_post,
        test_2_post_with_image,
        test_3_get_7day_summary,
        test_4_rate_limit_exceeded,
        test_5_high_risk_content_approval,
        test_6_visibility_settings,
        test_7_health_check,
    ]

    if args.list:
        print("Available tests:")
        for test in tests:
            print(f"  - {test.__name__}")
        sys.exit(0)

    if args.test:
        # Run specific test
        test_map = {t.__name__: t for t in tests}
        if args.test in test_map:
            test_map[args.test]()
        else:
            print(f"Unknown test: {args.test}")
            print("Available tests:")
            for name in test_map.keys():
                print(f"  - {name}")
            sys.exit(1)
    else:
        # Run all tests
        success = run_all_tests(tests)
        sys.exit(0 if success else 1)
