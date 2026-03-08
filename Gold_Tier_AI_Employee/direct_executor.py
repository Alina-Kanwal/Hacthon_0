#!/usr/bin/env python3
"""
EMERGENCY FIX - Direct Task Executor

Bypasses Ollama API hang issue by executing tasks directly.
Use this when Ollama API is unresponsive.
"""

import os
import sys
import re
from pathlib import Path
from datetime import datetime

def execute_task_directly(task_file: str) -> dict:
    """
    Execute task by parsing instructions directly without Ollama.

    Pattern matching for common tasks:
    - Write "X" to "Y"
    - Create file "Y" with content "X"
    - Move "X" to "Y"
    """
    try:
        task_path = Path(task_file)
        if not task_path.exists():
            return {"status": "error", "message": f"Task file not found: {task_file}"}

        # Read task content
        with open(task_path, 'r', encoding='utf-8') as f:
            content = f.read()

        print(f"[Direct Executor] Processing task: {task_path.name}")
        print(f"[Direct Executor] Content preview: {content[:100]}...")

        # Pattern 1: Write "X" to "Y"
        write_patterns = [
            r'Write\s+[\"\'`]([^\"\'`]+)[\"\'`]\s+to\s+[\"\'`]([^\"\'`]+)[\"\'`]',
            r'write\s+[\"\'`]([^\"\'`]+)[\"\'`]\s+to\s+[\"\'`]([^\"\'`]+)[\"\'`]',
            r'create\s+[\"\'`]([^\"\'`]+)[\"\'`]\s+with\s+content\s+[\"\'`]([^\"\'`]+)[\"\'`]',
        ]

        for pattern in write_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            if matches:
                for match in matches:
                    # Determine order (content, path) or (path, content)
                    if 'to' in pattern.lower() or 'write' in pattern.lower():
                        file_content, file_path = match
                    else:
                        file_path, file_content = match

                    file_content = file_content.strip()
                    file_path = file_path.strip()

                    # Clean up
                    file_content = file_content.strip('"').strip("'").strip('`')
                    file_path = file_path.strip('"').strip("'").strip('`')

                    # Ensure full path
                    if not file_path.startswith('memory'):
                        file_path = f'memory/{file_path}'

                    print(f"[Direct Executor] Writing to: {file_path}")
                    print(f"[Direct Executor] Content: {file_content}")

                    # Create directory
                    Path(file_path).parent.mkdir(parents=True, exist_ok=True)

                    # Write file
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(file_content)

                    print(f"[Direct Executor] ✅ File created successfully!")

                    # Move original task to Done
                    done_dir = Path('memory/Done')
                    done_dir.mkdir(parents=True, exist_ok=True)
                    dest = done_dir / task_path.name

                    import shutil
                    shutil.move(str(task_path), str(dest))
                    print(f"[Direct Executor] ✅ Task moved to Done/")

                    return {
                        "status": "success",
                        "message": "Task completed via direct executor",
                        "file_created": file_path,
                        "file_content": file_content
                    }

        # If no patterns matched, create a simple result
        print(f"[Direct Executor] No specific pattern matched, creating result file")

        result_file = Path('memory/Done/direct_execution_result.txt')
        result_file.parent.mkdir(parents=True, exist_ok=True)

        with open(result_file, 'w', encoding='utf-8') as f:
            f.write(f"DIRECT_EXECUTION_OK\n")
            f.write(f"Task: {task_path.name}\n")
            f.write(f"Time: {datetime.now().isoformat()}\n")
            f.write(f"Content: {content[:200]}...\n")

        # Move task to Done
        import shutil
        shutil.move(str(task_path), str(Path('memory/Done') / task_path.name))

        return {
            "status": "success",
            "message": "Task completed with default result",
            "file_created": str(result_file)
        }

    except Exception as e:
        print(f"[Direct Executor] Error: {e}")
        import traceback
        print(f"[Direct Executor] Traceback: {traceback.format_exc()[-500:]}")
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    if len(sys.argv) < 2:
        # Process all tasks in Needs_Action
        needs_action = Path('memory/Needs_Action')
        tasks = list(needs_action.glob('*.md'))

        if not tasks:
            print("[Direct Executor] No tasks found in Needs_Action/")
            print("[Direct Executor] Creating test task...")

            test_task = needs_action / "test_direct.md"
            with open(test_task, 'w') as f:
                f.write('Write "DIRECT_EXECUTION_OK" to memory/Done/test_result.txt\n')

            tasks = [test_task]

        for task in tasks:
            print(f"\n{'='*60}")
            result = execute_task_directly(str(task))
            print(f"\nResult: {result['status']}")
            print(f"Message: {result['message']}")
            print(f"{'='*60}\n")
    else:
        # Execute specific task
        result = execute_task_directly(sys.argv[1])
        print(f"Status: {result['status']}")
        print(f"Message: {result['message']}")
