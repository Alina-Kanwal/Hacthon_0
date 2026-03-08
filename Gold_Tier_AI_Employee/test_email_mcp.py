#!/usr/bin/env python3
"""
Email MCP Server - Test Cases

Comprehensive test suite for Email/Gmail integration.
Tests sending emails, attachments, HTML content, and approval workflows.
"""

import os
import sys
import json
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

from email_mcp import EmailMCPServer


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

def test_1_simple_email():
    """
    Test Case 1: Simple text email

    Tests:
    - Basic email creation
    - AI disclosure is added
    - Success response returned
    - Approval required (all emails need approval)
    """
    print_test_header("Test Case 1: Simple Text Email")

    try:
        server = EmailMCPServer()

        result = server.send_email(
            to="test@example.com",
            subject="Test email from Gold Tier AI",
            body="This is a test email from the Digital FTE AI system."
        )

        print(f"Result: {json.dumps(result, indent=2)}")

        # Validate result
        assert result.get('success') == True, "Email creation should succeed"
        assert 'email_id' in result, "Should return email_id"
        assert result.get('to') == "test@example.com", "Recipient should match"
        assert result.get('requires_approval') == True, "Email should require approval"
        assert 'AI assistant' in result.get('body', ''), "Should include AI disclosure"

        return print_test_result(True, "Simple email created successfully")

    except Exception as e:
        return print_test_result(False, f"Test failed with error: {e}")


def test_2_html_email():
    """
    Test Case 2: HTML email

    Tests:
    - HTML body support
    - Plain text fallback
    - Email with HTML content
    """
    print_test_header("Test Case 2: HTML Email")

    try:
        server = EmailMCPServer()

        html_body = """
        <html>
        <body>
            <h2>Test Email</h2>
            <p>This is a <strong>test email</strong> from Gold Tier AI.</p>
            <p><em>Enjoy!</em></p>
        </body>
        </html>
        """

        result = server.send_email(
            to="test@example.com",
            subject="HTML Test Email",
            body="Plain text version",
            html_body=html_body
        )

        print(f"Result: {json.dumps(result, indent=2)}")

        # Validate result
        assert result.get('success') == True, "HTML email should succeed"
        assert result.get('has_html') == True, "Should indicate HTML content"
        assert 'email_id' in result, "Should return email_id"

        return print_test_result(True, "HTML email created successfully")

    except Exception as e:
        return print_test_result(False, f"Test failed with error: {e}")


def test_3_high_risk_content():
    """
    Test Case 3: High-risk content detection

    Tests:
    - Password reset keywords detected
    - Links detected as high-risk
    - Urgent language detected
    - Risk factors properly flagged
    """
    print_test_header("Test Case 3: High-Risk Content Detection")

    try:
        server = EmailMCPServer()

        # Test 3a: Email with password keyword
        print("\n--- Test 3a: Password Reset ---")
        result = server.send_email(
            to="user@example.com",
            subject="Password Reset Request",
            body="Please click here to reset your password immediately."
        )

        print(f"Password result: {json.dumps(result, indent=2)}")

        assert result.get('requires_approval') == True, "Password email should require approval"
        assert result.get('has_risk_factors') == True, "Should detect risk factors"
        assert 'password' in result.get('risk_factors', []) or 'suspicious link' in result.get('risk_factors', []), "Should flag keywords"

        # Test 3b: Email with link
        print("\n--- Test 3b: Email with Link ---")
        result = server.send_email(
            to="user@example.com",
            subject="Check this link",
            body="Please visit https://example.com for more information."
        )

        print(f"Link result: {json.dumps(result, indent=2)}")

        assert result.get('requires_approval') == True, "Link email should require approval"
        assert result.get('has_risk_factors') == True, "Should detect links"

        return print_test_result(
            True,
            "High-risk content correctly detected and flagged"
        )

    except Exception as e:
        return print_test_result(False, f"Test failed with error: {e}")


def test_4_health_check():
    """
    Test Case 4: Health check

    Tests:
    - Health check endpoint
    - Mode detection (stub/production)
    - Credential check
    """
    print_test_header("Test Case 4: Health Check")

    try:
        server = EmailMCPServer()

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


def test_5_email_validation():
    """
    Test Case 5: Email validation

    Tests:
    - Missing recipient validation
    - Missing subject validation
    - Missing body validation
    """
    print_test_header("Test Case 5: Email Validation")

    try:
        server = EmailMCPServer()

        # Test 5a: Missing recipient
        print("\n--- Test 5a: Missing Recipient ---")
        try:
            result = server.send_email(
                to="",
                subject="Test",
                body="Test body"
            )
            assert result.get('success') == False, "Should fail with empty recipient"
            print("Correctly rejected empty recipient")
        except ValueError as e:
            print(f"Correctly raised ValueError: {e}")

        # Test 5b: Missing subject
        print("\n--- Test 5b: Missing Subject ---")
        try:
            result = server.send_email(
                to="test@example.com",
                subject="",
                body="Test body"
            )
            assert result.get('success') == False, "Should fail with empty subject"
            print("Correctly rejected empty subject")
        except ValueError as e:
            print(f"Correctly raised ValueError: {e}")

        # Test 5c: Missing body
        print("\n--- Test 5c: Missing Body ---")
        try:
            result = server.send_email(
                to="test@example.com",
                subject="Test",
                body=""
            )
            assert result.get('success') == False, "Should fail with empty body"
            print("Correctly rejected empty body")
        except ValueError as e:
            print(f"Correctly raised ValueError: {e}")

        return print_test_result(
            True,
            "Email validation working correctly"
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
            test_1_simple_email,
            test_2_html_email,
            test_3_high_risk_content,
            test_4_health_check,
            test_5_email_validation,
        ]

    print("=" * 60)
    print("EMAIL MCP SERVER - TEST SUITE")
    print("=" * 60)
    print(f"Total tests: {len(tests)}")
    print(f"Timestamp: {datetime.now().isoformat()}")

    # Check environment
    print("\n--- Environment Check ---")
    smtp_user = os.getenv('SMTP_USER')
    if smtp_user:
        print(f"[OK] SMTP_USER: {smtp_user}")
    else:
        print("[INFO] SMTP_USER: Not set (will use stub mode)")

    stub_mode = os.getenv('EMAIL_STUB_MODE', 'false').lower() == 'true'
    print(f"[INFO] Mode: {'Stub/Testing' if stub_mode else 'Production'}")

    # Run tests
    results = []
    for test in tests:
        try:
            passed = test()
            results.append((test.__name__, passed))
        except Exception as e:
            print(f"\n[FAILED] Test crashed: {e}")
            results.append((test.__name__, False))

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    passed = sum(1 for _, p in results if p)
    total = len(results)

    for name, p in results:
        status = "[PASSED]" if p else "[FAILED]"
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

    parser = argparse.ArgumentParser(description="Email MCP Server - Test Suite")
    parser.add_argument("--test", type=str, help="Run specific test")
    parser.add_argument("--list", action="store_true", help="List all tests")

    args = parser.parse_args()

    tests = [
        test_1_simple_email,
        test_2_html_email,
        test_3_high_risk_content,
        test_4_health_check,
        test_5_email_validation,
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
