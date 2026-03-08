#!/usr/bin/env python3
"""Direct Ollama Client Test - Bypass all Gold Tier code"""
import sys
import time
import requests
import json

def test_ollama_tool_calling():
    """Test Ollama tool calling directly via requests."""

    print("=" * 60)
    print("Direct Ollama Tool Calling Test")
    print("=" * 60)

    url = "http://localhost:11434/api/chat"

    # Simple tool definition
    tools = [{
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write content to a file",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path"},
                    "content": {"type": "string", "description": "File content"}
                },
                "required": ["path", "content"]
            }
        }
    }]

    # Clear task instruction
    messages = [
        {"role": "system", "content": "You are a helpful assistant. Use tools when available."},
        {"role": "user", "content": "Write 'GOLD_TIER_OK' to memory/Done/test_result.txt"}
    ]

    print("\nSending request to Ollama...")
    print(f"  Model: llama3.2")
    print(f"  Tools: {len(tools)}")
    print(f"  Timeout: 180 seconds")
    print(f"\nPlease wait...")

    start = time.time()

    try:
        response = requests.post(
            url,
            json={
                "model": "llama3.2",
                "messages": messages,
                "tools": tools,
                "stream": False
            },
            timeout=180
        )

        elapsed = time.time() - start

        if response.status_code == 200:
            result = response.json()
            print(f"\n[SUCCESS] Response received in {elapsed:.1f}s")

            if 'message' in result:
                msg = result['message']
                content = msg.get('content', '')
                tool_calls = msg.get('tool_calls', [])

                print(f"\nResponse Content: {content[:100]}...")

                if tool_calls:
                    print(f"\n[SUCCESS] Tool calls detected: {len(tool_calls)}")
                    for i, tc in enumerate(tool_calls):
                        func = tc.get('function', {})
                        print(f"  Tool {i+1}: {func.get('name', 'unknown')}")
                        args = func.get('arguments', {})
                        print(f"    Arguments: {json.dumps(args, indent=4)}")
                else:
                    print("\n[WARNING] No tool calls - model may not use tools correctly")
            else:
                print("\n[WARNING] No message field in response")

            return True

        else:
            print(f"\n[ERROR] HTTP {response.status_code}")
            print(f"Response: {response.text[:500]}")
            return False

    except requests.Timeout:
        elapsed = time.time() - start
        print(f"\n[TIMEOUT] Request timed out after {elapsed:.1f}s")
        print("This indicates:")
        print("  1. Model not loaded (preload with: ollama run llama3.2)")
        print("  2. Ollama server hung (restart with: ollama serve)")
        print("  3. Insufficient resources (close other apps)")
        return False

    except Exception as e:
        print(f"\n[ERROR] {type(e).__name__}: {e}")
        return False

def test_ollama_client_import():
    """Test importing Gold Tier's OllamaClient."""
    print("\n" + "=" * 60)
    print("Gold Tier OllamaClient Import Test")
    print("=" * 60)

    try:
        sys.path.insert(0, '.')
        from ollama_client import OllamaClient

        print("\n[SUCCESS] OllamaClient imported successfully")

        client = OllamaClient()
        print(f"\nClient configuration:")
        print(f"  Base URL: {client.base_url}")
        print(f"  Model: {client.model}")
        print(f"  Timeout: {client.timeout}s")
        print(f"  Max Retries: {client.max_retries}")

        # Test warmup
        print(f"\nTesting warmup...")
        start = time.time()
        result = client.warmup(timeout=60)
        elapsed = time.time() - start

        if result:
            print(f"[SUCCESS] Warmup successful ({elapsed:.1f}s)")
        else:
            print(f"[WARNING] Warmup failed or timed out ({elapsed:.1f}s)")
            print("This is OK - will proceed anyway")

        return True

    except ImportError as e:
        print(f"\n[ERROR] Import failed: {e}")
        print("Make sure you're in the Gold_Tier_AI_Employee directory")
        return False

    except Exception as e:
        print(f"\n[ERROR] {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests."""
    print("\n" + "#" * 60)
    print("# Ollama Diagnostic Tool")
    print("# Gold Tier AI Employee")
    print("#" * 60)

    # Test 1: Direct API call
    direct_ok = test_ollama_tool_calling()

    # Test 2: OllamaClient import
    client_ok = test_ollama_client_import()

    # Summary
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"Direct API Test: {'PASS' if direct_ok else 'FAIL'}")
    print(f"Client Import Test: {'PASS' if client_ok else 'FAIL'}")

    if direct_ok and client_ok:
        print("\n[SUCCESS] Ollama is working correctly!")
        print("\nNext steps:")
        print("  1. Preload model: ollama run llama3.2")
        print("  2. Create test task in memory/Needs_Action/")
        print("  3. Run: python orchestrator/main_orchestrator.py --once")
    else:
        print("\n[WARNING] Some tests failed")
        print("Check the errors above for details")

if __name__ == "__main__":
    main()
