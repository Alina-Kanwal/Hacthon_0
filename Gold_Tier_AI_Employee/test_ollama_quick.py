#!/usr/bin/env python3
"""Quick test for Ollama connectivity and response."""

import requests
import json
import time

OLLAMA_URL = "http://localhost:11434/api/chat"

def test_ollama():
    """Test Ollama with a simple request."""
    print("Testing Ollama connectivity...")

    payload = {
        "model": "llama3.2",
        "messages": [
            {"role": "user", "content": "Say 'Hello World' in one sentence."}
        ],
        "stream": False
    }

    print(f"Sending request to {OLLAMA_URL}...")
    start = time.time()

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=60)
        elapsed = time.time() - start

        print(f"Response received in {elapsed:.2f}s")
        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            message = result.get('message', {})
            content = message.get('content', 'No content')
            print(f"\nOllama Response:\n{content}")
            return True
        else:
            print(f"Error: {response.text}")
            return False

    except requests.Timeout:
        print("ERROR: Request timed out after 60 seconds")
        return False
    except Exception as e:
        print(f"ERROR: {e}")
        return False

if __name__ == "__main__":
    success = test_ollama()
    if success:
        print("\n✅ Ollama is working!")
    else:
        print("\n❌ Ollama test failed")
        print("\nTroubleshooting:")
        print("1. Make sure 'ollama serve' is running")
        print("2. Try preloading the model: ollama run llama3.2")
        print("3. Check if Ollama is responsive: curl http://localhost:11434/api/tags")
