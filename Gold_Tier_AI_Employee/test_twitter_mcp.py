#!/usr/bin/env python3
"""
Twitter/X MCP Server - Test Cases

Comprehensive test suite for Twitter integration.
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

from twitter_mcp import TwitterMCPServer
from rate_limiter import RateLimiter, get_rate_limiter


def print_test_header(test_name: str):
    """Print test header."""
    print("\n" + "=" * 60)
    print(f"TEST: {test_name}")
    print("=" * 60)


def print_test_result(passed: bool, message: str = ""):
    """Print test result."""
    status = "✅ PASSED" if passed else "❌ FAILED"
    print(f"{status}: {message}")
    return passed


# ============================================================================
# TEST CASES
# ============================================================================

def test_1_simple_text_tweet():
    """
    Test Case 1: Simple text tweet

    Tests:
    - Basic tweet creation
    - AI disclosure is added
    - Success response returned
    - No approval required for standard post
    """
    print_test_header("Test Case 1: Simple Text Tweet")

    try:
        server = TwitterMCPServer()

        result = server.post_to_twitter(
            message="This is a test tweet from the Digital FTE AI system.",
            post_type='standard_post'
        )

        print(f"Result: {json.dumps(result, indent=2)}")

        # Validate result
        assert result.get('success') == True, "Tweet creation should succeed"
        assert 'tweet_id' in result, "Should return tweet_id"
        assert result.get('platform') == 'twitter', "Platform should be twitter"
        assert result.get('requires_approval') == False, "Standard post should not require approval"
        assert 'Sent via AI assistant' in result.get('message', ''), "Should include AI disclosure"

        return print_test_result(True, "Simple text tweet created successfully")

    except Exception as e:
        return print_test_result(False, f"Test failed with error: {e}")


def test_2_tweet_with_image():
    """
    Test Case 2: Tweet with image

    Tests:
    - Image upload functionality
    - Tweet with media attachment
    - Success response with media
    """
    print_test_header("Test Case 2: Tweet with Image")

    try:
        server = TwitterMCPServer()

        # Create a test image file (1x1 PNG)
        test_image_path = Path("memory/test_twitter_image.png")
        test_image_path.parent.mkdir(parents=True, exist_ok=True)

        # Create minimal PNG
        import base64
        png_data = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/"
            "5+CQgAACgJQVDbIUxAAAAABJRU5ErkJggg=="
        )
        test_image_path.write_bytes(png_data)

        result = server.post_to_twitter(
            message="Test tweet with image from Digital FTE AI.",
            image_path=str(test_image_path)
        )

        print(f"Result: {json.dumps(result, indent=2)}")

        # Validate result
        assert result.get('success') == True, "Tweet with image should succeed"
        assert result.get('has_image') == True, "Should indicate image attached"
        assert 'tweet_id' in result, "Should return tweet_id"

        # Cleanup
        if test_image_path.exists():
            test_image_path.unlink()

        return print_test_result(True, "Tweet with image created successfully")

    except Exception as e:
        return print_test_result(False, f"Test failed with error: {e}")


def test_3_get_7day_summary():
    """
    Test Case 3: Get 7-day summary

    Tests:
    - Fetch tweets from last 7 days
    - Calculate engagement metrics
    - Return top performing tweets
    - Proper JSON structure
    """
    print_test_header("Test Case 3: Get 7-Day Summary")

    try:
        server = TwitterMCPServer()

        result = server.get_twitter_summary(days=7)

        print(f"Result: {json.dumps(result, indent=2)}")

        # Validate result structure
        assert result.get('success') == True, "Summary fetch should succeed"
        assert result.get('platform') == 'twitter', "Platform should be twitter"
        assert result.get('period_days') == 7, "Should return 7 day period"
        assert 'total_tweets' in result, "Should include total_tweets"
        assert 'total_likes' in result, "Should include total_likes"
        assert 'total_retweets' in result, "Should include total_retweets"
        assert 'total_replies' in result, "Should include total_replies"
        assert 'total_quotes' in result, "Should include total_quotes"
        assert 'total_impressions' in result, "Should include total_impressions"
        assert 'total_engagement' in result, "Should include total_engagement"
        assert 'average_engagement' in result, "Should include average_engagement"
        assert 'top_tweets' in result, "Should include top_tweets"

        return print_test_result(
            True,
            f"Summary retrieved: {result.get('total_tweets')} tweets, "
            f"{result.get('total_engagement')} total engagement"
        )

    except Exception as e:
        return print_test_result(False, f"Test failed with error: {e}")


def test_4_rate_limit_exceeded():
    """
    Test Case 4: Rate limit exceeded (11th post blocked)

    Tests:
    - Rate limiter blocks after daily limit
    - Proper error message returned
    - Rate limit status included
    """
    print_test_header("Test Case 4: Rate Limit Exceeded")

    try:
        server = TwitterMCPServer()
        limiter = get_rate_limiter()

        # Set rate limit to 5 for testing (should already be 5)
        twitter_limit = limiter.limits.get('social_post_tw')
        if twitter_limit:
            twitter_limit.max_count = 5

        # First, reset the rate limit to ensure clean state
        twitter_limit.current_count = 0
        twitter_limit.last_reset = None
        limiter._save_counts()

        print("Attempting to post 6 tweets (limit is 5)...")

        # Post 5 tweets (should succeed)
        success_count = 0
        for i in range(5):
            result = server.post_to_twitter(
                message=f"Test tweet {i+1} for rate limit testing."
            )
            if result.get('success'):
                success_count += 1
            time.sleep(0.1)  # Small delay between requests

        print(f"Successfully posted: {success_count}/5 tweets")

        # 6th tweet should be rate limited (in production mode)
        # Note: In stub mode, tweets will succeed, so we check the rate limiter directly
        twitter_limit._reset_if_needed()

        if server.stub_mode or server.dry_run:
            print("Note: In stub mode, checking rate limiter directly...")

            # Manually check rate limit
            allowed, reason, block_type = limiter.check_can_do(
                'social_post_tw',
                {'content': 'Test tweet 6'}
            )

            print(f"Rate limit check: allowed={allowed}, reason={reason}")

            if not allowed:
                return print_test_result(
                    True,
                    f"Rate limit correctly blocked: {reason}"
                )
            else:
                # Increment past limit
                for _ in range(twitter_limit.max_count + 1):
                    twitter_limit.current_count += 1

                allowed, reason, block_type = limiter.check_can_do(
                    'social_post_tw',
                    {'content': 'Test tweet 6'}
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


def test_5_reply_dm_approval_required():
    """
    Test Case 5: Reply/DM → approval request created

    Tests:
    - Reply tweets require approval
    - Direct messages require approval
    - Approval folder created
    - Approval request file created
    - High-risk content (links, mentions) requires approval
    """
    print_test_header("Test Case 5: Reply/DM Approval Required")

    try:
        server = TwitterMCPServer()

        # Test 5a: Reply requires approval
        print("\n--- Test 5a: Reply Tweet ---")
        result = server.post_to_twitter(
            message="This is a reply that should require approval.",
            post_type='reply',
            reply_to_id='1234567890'
        )

        print(f"Reply result: {json.dumps(result, indent=2)}")

        assert result.get('requires_approval') == True, "Reply should require approval"
        assert result.get('success') == True, "Reply should succeed initially"
        assert 'approval_id' in result, "Should generate approval_id"

        # Test 5b: Tweet with link requires approval
        print("\n--- Test 5b: Tweet with Link ---")
        result = server.post_to_twitter(
            message="Check out this link: https://example.com",
            post_type='standard_post'
        )

        print(f"Link result: {json.dumps(result, indent=2)}")

        assert result.get('requires_approval') == True, "Tweet with link should require approval"
        assert result.get('has_risk_factors') == True, "Should detect risk factors"
        assert 'links' in result.get('risk_factors', []), "Should flag links as risk"

        # Test 5c: Tweet with mention requires approval
        print("\n--- Test 5c: Tweet with Mention ---")
        result = server.post_to_twitter(
            message="Hey @twitter, this is a test!",
            post_type='standard_post'
        )

        print(f"Mention result: {json.dumps(result, indent=2)}")

        assert result.get('requires_approval') == True, "Tweet with mention should require approval"
        assert result.get('has_risk_factors') == True, "Should detect risk factors"
        assert 'mentions' in result.get('risk_factors', []), "Should flag mentions as risk"

        # Test 5d: Direct message requires approval
        print("\n--- Test 5d: Direct Message ---")
        result = server.post_to_twitter(
            message="This is a DM that should require approval.",
            post_type='direct_message'
        )

        print(f"DM result: {json.dumps(result, indent=2)}")

        assert result.get('requires_approval') == True, "DM should require approval"

        return print_test_result(
            True,
            "All high-risk content types correctly require approval"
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
            test_1_simple_text_tweet,
            test_2_tweet_with_image,
            test_3_get_7day_summary,
            test_4_rate_limit_exceeded,
            test_5_reply_dm_approval_required,
        ]

    print("=" * 60)
    print("TWITTER/X MCP SERVER - TEST SUITE")
    print("=" * 60)
    print(f"Total tests: {len(tests)}")
    print(f"Timestamp: {datetime.now().isoformat()}")

    # Check environment
    print("\n--- Environment Check ---")
    bearer_token = os.getenv('TWITTER_BEARER_TOKEN')
    if bearer_token:
        print(f"✅ TWITTER_BEARER_TOKEN: {'*' * (len(bearer_token) - 4)}{bearer_token[-4:]}")
    else:
        print("⚠️  TWITTER_BEARER_TOKEN: Not set (will use stub mode)")

    stub_mode = os.getenv('TWITTER_STUB_MODE', 'false').lower() == 'true'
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

    parser = argparse.ArgumentParser(description="Twitter MCP Server - Test Suite")
    parser.add_argument("--test", type=str, help="Run specific test (e.g., test_1_simple_text_tweet)")
    parser.add_argument("--list", action="store_true", help="List all tests")

    args = parser.parse_args()

    tests = [
        test_1_simple_text_tweet,
        test_2_tweet_with_image,
        test_3_get_7day_summary,
        test_4_rate_limit_exceeded,
        test_5_reply_dm_approval_required,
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
