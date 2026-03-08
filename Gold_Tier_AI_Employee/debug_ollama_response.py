#!/usr/bin/env python3
"""Debug Ollama response format to fix parsing"""
import requests
import json

# Make the same request
url = "http://localhost:11434/api/chat"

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

messages = [
    {"role": "system", "content": "You are a helpful assistant. Use tools when available."},
    {"role": "user", "content": "Write 'GOLD_TIER_OK' to memory/Done/test_result.txt"}
]

print("Sending request...")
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

print(f"\nStatus: {response.status_code}")
result = response.json()

print(f"\n=== FULL RESPONSE ===")
print(json.dumps(result, indent=2))

print(f"\n=== STRUCTURE ANALYSIS ===")
print(f"Has 'message': {'message' in result}")
if 'message' in result:
    msg = result['message']
    print(f"Has 'content': {'content' in msg}")
    print(f"Has 'tool_calls': {'tool_calls' in msg}")
    if 'content' in msg:
        print(f"\nContent type: {type(msg['content'])}")
        print(f"Content preview: {str(msg['content'])[:200]}...")

    if 'tool_calls' in msg:
        print(f"\ntool_calls: {msg['tool_calls']}")

print(f"\nFinish reason: {result.get('done_reason', 'unknown')}")
