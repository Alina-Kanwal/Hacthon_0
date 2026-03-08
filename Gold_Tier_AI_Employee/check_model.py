#!/usr/bin/env python3
"""
Check Ollama model capabilities
"""

import requests
import json

def check_model():
    """Check which models are available and test tool calling format."""

    print("=" * 60)
    print("Ollama Model Diagnostic")
    print("=" * 60)

    # Check available models
    print("\n1. Checking available models...")
    try:
        response = requests.get("http://localhost:11434/api/tags")
        if response.status_code == 200:
            data = response.json()
            models = data.get('models', [])
            print(f"   Found {len(models)} models:")
            for model in models:
                print(f"   - {model.get('name')} (size: {model.get('size', 0) / 1024 / 1024 / 1024:.1f}GB)")
        else:
            print(f"   Error: {response.status_code}")
            return False
    except Exception as e:
        print(f"   Error: {e}")
        return False

    # Test current model
    print("\n2. Testing llama3.2 model...")
    test_payload = {
        "model": "llama3.2",
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Say 'TEST OK' exactly."}
        ],
        "stream": False
    }

    try:
        response = requests.post(
            "http://localhost:11434/api/chat",
            json=test_payload,
            timeout=30
        )

        if response.status_code == 200:
            data = response.json()
            content = data.get('message', {}).get('content', '')
            print(f"   ✅ Model responding!")
            print(f"   Response: {content[:100]}")
        else:
            print(f"   ❌ Error: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    # Test tool calling
    print("\n3. Testing tool calling support...")
    tool_payload = {
        "model": "llama3.2",
        "messages": [
            {"role": "system", "content": "You are a helpful assistant. Use the provided tools."},
            {"role": "user", "content": "What's 2+2? Use the calculator tool."}
        ],
        "tools": [
            {
                "type": "function",
                "function": {
                    "name": "calculator",
                    "description": "Add two numbers",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "a": {"type": "number"},
                            "b": {"type": "number"}
                        },
                        "required": ["a", "b"]
                    }
                }
            }
        ],
        "stream": False
    }

    try:
        response = requests.post(
            "http://localhost:11434/api/chat",
            json=tool_payload,
            timeout=30
        )

        if response.status_code == 200:
            data = response.json()
            message = data.get('message', {})

            has_tool_calls = 'tool_calls' in message
            content = message.get('content', '')

            print(f"   Response has tool_calls: {has_tool_calls}")

            if has_tool_calls:
                print(f"   ✅ Tool calling SUPPORTED!")
                tool_calls = message.get('tool_calls', [])
                print(f"   Found {len(tool_calls)} tool calls")
                for tc in tool_calls:
                    print(f"   - {tc}")
            else:
                print(f"   ⚠️  No tool_calls in response")
                print(f"   Content: {content[:200]}")
                print(f"\n   This model may not support native tool calling.")
                print(f"   The fallback mechanism will handle this.")

        else:
            print(f"   ❌ Error: {response.status_code}")
            return False

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    print("\n" + "=" * 60)
    print("Diagnostic complete!")
    print("=" * 60)
    return True

if __name__ == "__main__":
    check_model()
