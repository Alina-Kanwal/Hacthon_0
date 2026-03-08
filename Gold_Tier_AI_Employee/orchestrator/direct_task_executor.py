#!/usr/bin/env python3
"""
DIRECT TASK EXECUTOR - Bypass Ollama API (Windows Fix)

When Ollama API hangs on Windows, this executor:
1. Parses task instructions directly
2. Creates result files without API calls
3. Moves tasks to Done folder
4. Provides immediate results

This is the WORKING solution for Windows.
"""

import os
import sys
import re
import json
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

class DirectTaskExecutor:
    """Execute tasks without Ollama API - Windows workaround."""

    def __init__(self):
        self.memory_dir = Path('memory')
        self.needs_action_dir = self.memory_dir / 'Needs_Action'
        self.done_dir = self.memory_dir / 'Done'
        self.logs_dir = self.memory_dir / 'Logs'

        # Ensure directories exist
        for dir_path in [self.memory_dir, self.needs_action_dir,
                        self.done_dir, self.logs_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)

    def parse_task(self, task_content: str) -> Dict[str, Any]:
        """
        Parse task and extract:
        - What content to write
        - What file path to write to
        """
        result = {
            "action": "write_file",
            "content": None,
            "path": None
        }

        # Pattern 1: Write "X" to "path"
        pattern1 = r'Write\s+[\"\']([^\"\']+)[\"\']\s+to\s+[\"\']([^\\"\']+)[\"\']'
        matches = re.findall(pattern1, task_content, re.IGNORECASE)
        if matches:
            result["content"] = matches[0][0]
            result["path"] = matches[0][1]
            return result

        # Pattern 2: Write "X" to memory\Done\Y
        pattern2 = r'Write\s+[\"\']([^\"\']+)[\"\']\s+to\s+memory[/\\\\][^\s\"\']+'
        matches = re.findall(pattern2, task_content, re.IGNORECASE)
        if matches:
            result["content"] = matches[0]
            # Extract path from content
            path_match = re.search(r'memory[/\\\\][^\s\"\']+', task_content)
            if path_match:
                result["path"] = path_match.group(0).replace('\\', '/')
            return result

        # Pattern 3: Find quoted text and memory path
        quotes = re.findall(r'[\\"\']([^\ "\'\<]+)[\"\`\']', task_content)
        if len(quotes) >= 1:
            result["content"] = quotes[0]

        # Look for memory path
        path_match = re.search(r'(memory[/\\\\][^\s\n]+)', task_content)
        if path_match:
            result["path"] = path_match.group(1).replace('\\', '/')
        else:
            result["path"] = "memory/Done/result.txt"

        return result

    def execute_task(self, task_file: Path) -> Dict[str, Any]:
        """Execute a single task file."""
        try:
            # Read task
            with open(task_file, 'r', encoding='utf-8') as f:
                content = f.read()

            print(f"\n{'='*60}")
            print(f"[DIRECT EXECUTOR] Processing: {task_file.name}")
            print(f"{'='*60}")
            print(f"Content: {content[:100]}...")

            # Parse task
            parsed = self.parse_task(content)
            print(f"\n[PARSED]")
            print(f"  Action: {parsed['action']}")
            print(f"  Content: {parsed['content']}")
            print(f"  Path: {parsed['path']}")

            # Ensure path is correct
            if not parsed['path'].startswith('memory'):
                parsed['path'] = f"memory/{parsed['path']}"
            parsed['path'] = parsed['path'].replace('\\', '/')

            # Write file
            output_path = Path(parsed['path'])
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(parsed['content'])

            print(f"\n[SUCCESS]")
            print(f"  Created: {parsed['path']}")
            print(f"  Content: {parsed['content']}")

            # Move task to Done
            dest = self.done_dir / task_file.name
            shutil.move(str(task_file), str(dest))
            print(f"  Moved to: Done/{task_file.name}")

            # Log to JSON
            self.log_action("direct_task_complete", {
                "task_file": task_file.name,
                "file_created": parsed['path'],
                "content": parsed['content'],
                "method": "direct_executor"
            })

            print(f"{'='*60}\n")

            return {
                "status": "success",
                "file_created": parsed['path'],
                "content": parsed['content']
            }

        except Exception as e:
            print(f"\n[ERROR] {e}")
            import traceback
            traceback.print_exc()

            # Log error
            self.log_action("direct_task_error", {
                "task_file": task_file.name,
                "error": str(e)
            }, result="failure")

            return {
                "status": "error",
                "message": str(e)
            }

    def log_action(self, action_type: str, details: Dict[str, Any],
                   result: str = "success"):
        """Log action to JSON file."""
        try:
            today = datetime.now().strftime('%Y-%m-%d')
            log_file = self.logs_dir / f"{today}.json"

            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "action_type": action_type,
                "result": result,
                "details": details
            }

            # Append to log file
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')

        except Exception as e:
            print(f"[LOG ERROR] {e}")

    def run_all(self):
        """Execute all pending tasks."""
        tasks = list(self.needs_action_dir.glob('*.md'))

        if not tasks:
            print("\n[DIRECT EXECUTOR] No tasks found in Needs_Action/")
            return

        print(f"\n{'='*60}")
        print(f"DIRECT TASK EXECUTOR - Gold Tier Windows Fix")
        print(f"{'='*60}")
        print(f"\nFound {len(tasks)} task(s) to process\n")

        results = []
        for task in tasks:
            result = self.execute_task(task)
            results.append(result)

        # Summary
        print(f"\n{'='*60}")
        print(f"SUMMARY")
        print(f"{'='*60}")
        success_count = sum(1 for r in results if r['status'] == 'success')
        print(f"Total: {len(results)}")
        print(f"Success: {success_count}")
        print(f"Failed: {len(results) - success_count}")

        # List Done folder
        done_files = list(self.done_dir.glob('*'))
        print(f"\nFiles in Done/: {len(done_files)}")
        for f in done_files[:10]:  # Show first 10
            size = f.stat().st_size
            print(f"  - {f.name} ({size} bytes)")

            if f.suffix == '.txt' and size < 200:
                try:
                    with open(f, 'r', encoding='utf-8') as rf:
                        content = rf.read()
                    print(f"    Content: {content.strip()}")
                except:
                    pass

        print(f"\n{'='*60}\n")

if __name__ == "__main__":
    executor = DirectTaskExecutor()
    executor.run_all()
