#!/usr/bin/env python3
"""
Quick diagnostic test for Gold Tier - Debug tool calling issue
"""

import sys
import json
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))

def test_ollama_tool_calling():
    """Test if Ollama can generate tool calls."""
    from ollama_client import OllamaClient

    print("=" * 60)
    print("TEST: Ollama Tool Calling")
    print("=" * 60)

    client = OllamaClient()

    # Simple tool definition
    tools = [{
        "type": "function",
        "function": {
            "name": "test_write",
            "description": "Write a test file",
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {"type": "string", "description": "Content to write"},
                    "path": {"type": "string", "description": "File path"}
                },
                "required": ["content", "path"]
            }
        }
    }]

    messages = [
        {"role": "system", "content": "You are a helpful assistant. Use the available tools."},
        {"role": "user", "content": "Please write 'Hello World' to memory/Done/test.txt using the test_write tool."}
    ]

    print("\nSending test request to Ollama...")
    print("This tests if Ollama can call tools correctly.")

    try:
        response = client.call_ollama(messages, tools=tools, max_iterations=1)

        print(f"\n✅ Response received!")
        print(f"Content length: {len(response.content) if response.content else 0}")
        print(f"Tool calls: {len(response.tool_calls) if response.tool_calls else 0}")

        if response.content:
            print(f"\nContent preview:\n{response.content[:500]}")

        if response.tool_calls:
            print(f"\n✅ Tool calls found:")
            for tc in response.tool_calls:
                print(f"  - {tc.name}: {tc.arguments}")
        else:
            print(f"\n⚠️  No tool calls generated!")
            print("This is why tasks aren't completing - Ollama isn't calling tools.")

        return response.tool_calls is not None and len(response.tool_calls) > 0

    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False

def test_simple_ollama():
    """Test basic Ollama connection."""
    from ollama_client import OllamaClient

    print("\n" + "=" * 60)
    print("TEST: Simple Ollama Connection")
    print("=" * 60)

    client = OllamaClient()

    try:
        response = client.call_ollama_simple("Say 'Hello World' in exactly those words.")

        print(f"\n✅ Ollama Response: {response}")
        return True

    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False

def main():
    """Run all diagnostic tests."""
    print("\n" + "=" * 60)
    print("Gold Tier Diagnostic Tool")
    print("=" * 60)

    # Test 1: Simple connection
    simple_ok = test_simple_ollama()

    # Test 2: Tool calling
    tools_ok = test_ollama_tool_calling()

    # Summary
    print("\n" + "=" * 60)
    print("DIAGNOSTIC SUMMARY")
    print("=" * 60)
    print(f"Simple Connection: {'✅ OK' if simple_ok else '❌ FAIL'}")
    print(f"Tool Calling: {'✅ OK' if tools_ok else '❌ FAIL'}")

    if not tools_ok:
        print("\n" + "!" * 60)
        print("ISSUE FOUND: Ollama is not generating tool calls!")
        print("!" * 60)
        print("\nThis is why tasks aren't completing.")
        print("\nPossible solutions:")
        print("1. Try a different model (ollama pull qwen2.5-coder:7b)")
        print("2. Check if llama3.2 supports tool calling")
        print("3. The system needs fallback text parsing (already added)")
        print("\nThe fallback mechanism in ralph_loop.py should now handle this.")

    print("\n" + "=" * 60)

if __name__ == "__main__":
    main()
