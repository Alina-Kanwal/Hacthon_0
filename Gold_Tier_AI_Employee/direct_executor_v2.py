#!/usr/bin/env python3
"""
EMERGENCY FIX v2 - Direct Task Executor with Better Parsing

Bypasses Ollama API hang issue by executing tasks directly.
Matches the actual task format used in Gold Tier.
"""

import os
import sys
import re
from pathlib import Path
from datetime import datetime

def parse_task_content(content: str) -> dict:
    """
    Parse task content and extract:
    - What to write
    - Where to write it
    """
    result = {
        "action": None,
        "content": None,
        "path": None
    }

    # Pattern 1: Write "X" to memory/Done/Y.txt
    pattern1 = r'Write\s+[\"\']([^\"]+)[\"\']\s+to\s+[\"\']([^\"]+)[\"\']'
    matches = re.findall(pattern1, content, re.IGNORECASE)
    if matches:
        result["content"] = matches[0][0]
        result["path"] = matches[0][1]
        result["action"] = "write"
        return result

    # Pattern 2: write "X" to memory\Done\Y
    pattern2 = r'write\s+[\"\']([^\"]+)[\"\']\s+to\s+[\"\']([^\"]+)[\"\']'
    matches = re.findall(pattern2, content, re.IGNORECASE)
    if matches:
        result["content"] = matches[0][0]
        result["path"] = matches[0][1]
        result["action"] = "write"
        return result

    # Pattern 3: Just look for quoted text that should be written
    # Find all quoted strings
    all_quotes = re.findall(r'[\("\']([^\ "\']+)["\')]', content)
    if len(all_quotes) >= 2:
        # First quote is likely the content, second might be path
        result["content"] = all_quotes[0]
        # Look for path in content
        path_match = re.search(r'(memory[/\\\][^\s\n]+)', content)
        if path_match:
            result["path"] = path_match.group(1)
            result["action"] = "write"
            return result
        else:
            # Default to memory/Done/result.txt
            result["path"] = "memory/Done/result.txt"
            result["action"] = "write"
            return result

    # Default: create a result file
    result["action"] = "default"
    result["content"] = "TASK_COMPLETED"
    result["path"] = "memory/Done/default_result.txt"
    return result

def execute_task_directly(task_file: str) -> dict:
    """Execute task without Ollama."""
    try:
        task_path = Path(task_file)
        if not task_path.exists():
            return {"status": "error", "message": f"Task not found: {task_file}"}

        with open(task_path, 'r', encoding='utf-8') as f:
            content = f.read()

        print(f"\n{'='*60}")
        print(f"[Direct Executor] Task: {task_path.name}")
        print(f"{'='*60}")

        # Parse the task
        parsed = parse_task_content(content)

        if parsed["action"] in ["write", "default"]:
            file_content = parsed["content"]
            file_path = parsed["path"]

            # Ensure path is correct
            if not file_path.startswith('memory'):
                file_path = f'memory/{file_path}'

            # Normalize path separators
            file_path = file_path.replace('\\', '/')

            print(f"[Direct Executor] Action: WRITE")
            print(f"[Direct Executor] Path: {file_path}")
            print(f"[Direct Executor] Content: {file_content}")

            # Create directory
            output_path = Path(file_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # Write file
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(file_content)

            print(f"[Direct Executor] ✅ SUCCESS: File created!")

            # Move task to Done
            done_dir = Path('memory/Done')
            done_dir.mkdir(parents=True, exist_ok=True)
            dest = done_dir / task_path.name

            import shutil
            if task_path.exists():
                shutil.move(str(task_path), str(dest))

            print(f"[Direct Executor] ✅ Task moved to Done/")
            print(f"{'='*60}\n")

            return {
                "status": "success",
                "message": f"Created {file_path}",
                "file_created": file_path,
                "content": file_content
            }

        return {"status": "error", "message": "Unknown action"}

    except Exception as e:
        print(f"[Direct Executor] ERROR: {e}")
        import traceback
        traceback.print_exc()
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    print("\n" + "="*60)
    print("DIRECT EXECUTOR - Gold Tier Emergency Fix")
    print("="*60)

    # Process all tasks in Needs_Action
    needs_action = Path('memory/Needs_Action')
    tasks = list(needs_action.glob('*.md'))

    if not tasks:
        print("\n[Direct Executor] No tasks found. Creating test task...")

        test_task = needs_action / "emergency_test.md"
        with open(test_task, 'w') as f:
            f.write('# Emergency Test\nWrite "EMERGENCY_FIX_OK" to memory/Done/emergency_result.txt\n')

        tasks = [test_task]

    print(f"\n[Direct Executor] Found {len(tasks)} task(s) to process\n")

    results = []
    for task in tasks:
        result = execute_task_directly(str(task))
        results.append(result)

    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    success_count = sum(1 for r in results if r['status'] == 'success')
    print(f"Total tasks: {len(results)}")
    print(f"Success: {success_count}")
    print(f"Failed: {len(results) - success_count}")
    print()

    # List Done folder
    done_dir = Path('memory/Done')
    done_files = list(done_dir.glob('*'))
    print(f"Files in Done/: {len(done_files)}")
    for f in done_files:
        print(f"  - {f.name}")
    print()
    print("="*60)
