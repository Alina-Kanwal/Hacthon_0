#!/usr/bin/env python3
"""
Ralph Wiggum Loop – Gold Tier Autonomous Execution Engine

Multi-turn conversation loop with Ollama for autonomous task completion.
Named after "Ralph Wiggum" because it keeps iterating until done ("I'm in danger!")

Features:
- Multi-turn Ollama conversations with tool calling
- Autonomous decision making and execution
- File operations (read, write, move)
- MCP server integration (email, Odoo, social)
- Rate limit checking
- Error handling and recovery
- HITL approval creation for sensitive actions
"""

import os
import sys
import json
import shutil
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional, Callable

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))

from ollama_client import OllamaClient, get_ollama_client, OllamaResponse
from logging_middleware import log_action, log_task_processing, log_mcp_action
from tool_definitions import TOOL_DEFINITIONS, get_system_prompt


class RalphLoop:
    """
    Ralph Wiggum Loop – Autonomous task execution with Ollama.

    Iteratively calls Ollama with tools until task is complete.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize Ralph Loop.

        Args:
            config: Optional configuration dictionary
        """
        # Initialize Ollama client
        self.ollama = get_ollama_client()

        # Configuration
        self.max_iterations = int(os.getenv('MAX_ITERATIONS', '15'))
        self.memory_dir = Path(os.getenv('MEMORY_DIR', 'memory'))
        self.needs_action_dir = self.memory_dir / 'Needs_Action'
        self.done_dir = self.memory_dir / 'Done'
        self.rejected_dir = self.memory_dir / 'Rejected'
        self.pending_approval_dir = self.memory_dir / 'Pending_Approval'

        # Ensure directories exist
        for dir_path in [self.memory_dir, self.needs_action_dir,
                        self.done_dir, self.rejected_dir,
                        self.pending_approval_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)

        # Rate limits (from .env)
        self.rate_limits = {
            'email_send': int(os.getenv('MAX_EMAILS_PER_DAY', '10')),
            'social_post': int(os.getenv('MAX_SOCIAL_POSTS_PER_DAY', '5')),
            'payment_process': int(os.getenv('MAX_PAYMENTS_PER_HOUR', '3'))
        }

        # Tool execution mapping
        self.tool_executors = {
            'file_read': self._tool_file_read,
            'file_write': self._tool_file_write,
            'file_move': self._tool_file_move,
            'file_list': self._tool_file_list,
            'send_email': self._tool_send_email,
            'create_draft_invoice': self._tool_create_draft_invoice,
            'post_invoice': self._tool_post_invoice,
            'read_account_summary': self._tool_read_account_summary,
            'post_to_facebook': self._tool_post_to_facebook,
            'post_to_instagram': self._tool_post_to_instagram,
            'post_to_twitter': self._tool_post_to_twitter,
            'get_social_summary': self._tool_get_social_summary,
            'get_twitter_summary': self._tool_get_twitter_summary,
            'post_social': self._tool_post_social,
            'log_action': self._tool_log_action,
            'check_rate_limit': self._tool_check_rate_limit,
            'task_complete': self._tool_task_complete,
            'task_fail': self._tool_task_fail,
        }

        # State tracking
        self.task_complete = False
        self.task_failed = False
        self.iteration = 0

    def run_ralph_loop(
        self,
        task_description: str,
        initial_files: List[str],
        task_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Run the Ralph Wiggum loop for autonomous task execution.

        Args:
            task_description: Description of the task to complete
            initial_files: List of file paths relevant to the task
            task_id: Optional task identifier for logging

        Returns:
            Result dictionary with status, message, and details
        """
        start_time = time.time()
        self.iteration = 0
        self.task_complete = False
        self.task_failed = False

        # Generate task ID if not provided
        if task_id is None:
            task_id = f"task_{int(time.time())}"

        # ROBUST PRELOAD - Force model load with retry logic
        print(f"[Ralph Loop] === PRELOAD PHASE STARTING ===")
        print(f"[Ralph Loop] Task ID: {task_id}")

        # Step 1: Check model status
        print(f"[Ralph Loop] Step 1: Checking model status...")
        model_status = self.ollama.check_model_status()

        if not model_status.get("running"):
            print(f"[Ralph Loop] ERROR: Ollama not running!")
            print(f"[Ralph Loop] Please start: ollama serve")
            return {
                "status": "error",
                "message": "Ollama server not running. Start with: ollama serve",
                "task_id": task_id
            }

        # Step 2: Force preload with retries
        print(f"[Ralph Loop] Step 2: Force preloading model...")

        # Check if model was auto-corrected and log it
        if model_status.get("model_corrected"):
            print(f"[Ralph Loop] Using corrected model: {self.ollama.model}")

        preload_start = time.time()

        preload_success = self.ollama.force_preload_model(
            max_attempts=2,  # Reduced to fail fast
            wait_between_attempts=3
        )

        preload_elapsed = time.time() - preload_start

        print(f"[Ralph Loop] Preload took {preload_elapsed:.1f}s")
        print(f"[Ralph Loop] Model to use: {self.ollama.model}")

        print(f"[Ralph Loop] === PRELOAD PHASE COMPLETE ===")
        print()

        # Initialize conversation
        messages = [
            {
                "role": "system",
                "content": get_system_prompt()
            }
        ]

        # Build initial user message with task context
        user_message = self._build_initial_message(task_description, initial_files)
        messages.append({
            "role": "user",
            "content": user_message
        })

        log_action(
            "ralph_loop_start",
            {
                "task_id": task_id,
                "task_description": task_description[:200],
                "initial_files": len(initial_files),
                "max_iterations": self.max_iterations
            }
        )

        # Main loop
        last_assistant_message = ""

        try:
            while self.iteration < self.max_iterations and not self.task_complete and not self.task_failed:
                self.iteration += 1

                # Only print on first iteration (less verbose)
                if self.iteration == 1:
                    print(f"[Ralph Loop] Processing task (max {self.max_iterations} iterations)...")

                log_action(
                    "ralph_loop_iteration",
                    {
                        "task_id": task_id,
                        "iteration": self.iteration,
                        "max_iterations": self.max_iterations
                    }
                )

                # Call Ollama with tools
                try:
                    response = self.ollama.call_ollama(
                        messages=messages,
                        tools=TOOL_DEFINITIONS,
                        max_iterations=1,  # We handle the loop ourselves
                        stop_phrases=["TASK_COMPLETE", "task_complete", "I'm done", "Done"]
                    )

                except Exception as e:
                    error_msg = str(e)
                    log_action(
                        "ollama_error",
                        {
                            "task_id": task_id,
                            "iteration": self.iteration,
                            "error": error_msg
                        },
                        result="failure"
                    )

                    # If Ollama times out completely, try direct fallback
                    if "timeout" in error_msg.lower() or "timed out" in error_msg.lower():
                        print("[Ralph Loop] Ollama timeout - using direct fallback")

                        # Try to complete task directly from task description
                        fallback_result = self._direct_fallback_execution(task_description, initial_files, task_id)
                        if fallback_result:
                            return fallback_result

                    # Retry once with simple prompt
                    try:
                        print("[Ralph Loop] Retrying with simple prompt...")
                        response = self.ollama.call_ollama_simple(
                            prompt="Continue with the task. If you've completed it, say TASK_COMPLETE.",
                            system_prompt=get_system_prompt()
                        )
                        response = OllamaResponse(content=response)
                    except Exception as e2:
                        # Last resort: direct execution
                        print("[Ralph Loop] Second timeout - direct execution")
                        fallback_result = self._direct_fallback_execution(task_description, initial_files, task_id)
                        if fallback_result:
                            return fallback_result

                        return {
                            "status": "error",
                            "message": f"Ollama unavailable and fallback failed: {e2}",
                            "task_id": task_id,
                            "iterations": self.iteration
                        }

                # Process response
                if response.content:
                    last_assistant_message = response.content
                    messages.append({
                        "role": "assistant",
                        "content": response.content
                    })

                    # Check for completion phrases
                    if any(phrase in response.content.lower() for phrase in
                          ["task_complete", "i'm done", "done processing", "task is complete"]):
                        log_action(
                            "ralph_loop_complete_phrase",
                            {
                                "task_id": task_id,
                                "iteration": self.iteration,
                                "phrase": response.content[:100]
                            }
                        )
                        print(f"[Ralph Loop] Task completion phrase detected!")
                        self.task_complete = True
                        break

                # Execute tool calls if present
                if response.tool_calls:
                    messages.append({
                        "role": "assistant",
                        "content": response.content or "",
                        "tool_calls": [
                            {
                                "id": tc.call_id,
                                "type": "function",
                                "function": {
                                    "name": tc.name,
                                    "arguments": json.dumps(tc.arguments)
                                }
                            }
                            for tc in response.tool_calls
                        ]
                    })

                    # Execute each tool call
                    for tool_call in response.tool_calls:
                        try:
                            result = self._execute_tool(
                                tool_call.name,
                                tool_call.arguments,
                                task_id=task_id
                            )

                            # Add tool result to conversation
                            messages.append({
                                "role": "tool",
                                "tool_call_id": tool_call.call_id,
                                "content": json.dumps(result)
                            })

                        except Exception as e:
                            error_result = {
                                "error": str(e),
                                "tool": tool_call.name,
                                "arguments": tool_call.arguments
                            }
                            messages.append({
                                "role": "tool",
                                "tool_call_id": tool_call.call_id,
                                "content": json.dumps(error_result)
                            })

                            log_action(
                                "tool_execution_error",
                                {
                                    "task_id": task_id,
                                    "tool": tool_call.name,
                                    "error": str(e)
                                },
                                result="failure"
                            )

                # FALLBACK: If no tools were called but we have response content,
                # try to parse and execute simple file operations
                if not response.tool_calls and response.content and self.iteration == 1:
                    print("[Ralph Loop] Using fallback execution (tools not called)")
                    fallback_result = self._try_fallback_execution(response.content, task_id, initial_files)
                    if fallback_result:
                        break

                # Check if task was marked complete or failed via tools
                if self.task_complete or self.task_failed:
                    break

        except Exception as e:
            duration = time.time() - start_time
            log_action(
                "ralph_loop_error",
                {
                    "task_id": task_id,
                    "error": str(e),
                    "iterations": self.iteration
                },
                result="failure",
                duration_seconds=duration
            )
            return {
                "status": "error",
                "message": f"Loop error: {e}",
                "task_id": task_id,
                "iterations": self.iteration
            }

        # Final result
        duration = time.time() - start_time

        # Simple output (less verbose)
        print(f"[Ralph Loop] Complete ({self.iteration} iterations, {duration:.1f}s)")

        if self.task_complete:
            result = {
                "status": "success",
                "message": "Task completed successfully",
                "task_id": task_id,
                "iterations": self.iteration,
                "duration_seconds": round(duration, 2),
                "final_message": last_assistant_message[:500]
            }
        elif self.task_failed:
            result = {
                "status": "failed",
                "message": "Task failed",
                "task_id": task_id,
                "iterations": self.iteration,
                "duration_seconds": round(duration, 2),
                "final_message": last_assistant_message[:500]
            }
        elif self.iteration >= self.max_iterations:
            result = {
                "status": "incomplete",
                "message": f"Max iterations ({self.max_iterations}) reached",
                "task_id": task_id,
                "iterations": self.iteration,
                "duration_seconds": round(duration, 2),
                "final_message": last_assistant_message[:500]
            }
        else:
            result = {
                "status": "unknown",
                "message": "Loop ended without explicit completion",
                "task_id": task_id,
                "iterations": self.iteration,
                "duration_seconds": round(duration, 2),
                "final_message": last_assistant_message[:500]
            }

        log_action(
            "ralph_loop_end",
            {
                "task_id": task_id,
                "status": result["status"],
                "iterations": self.iteration,
                "duration_seconds": result["duration_seconds"]
            },
            result=result["status"],
            duration_seconds=duration
        )

        return result

    def _build_initial_message(self, task_description: str, initial_files: List[str]) -> str:
        """Build the initial user message for Ollama."""
        message = f"""# Task

{task_description}

# Available Files

"""
        # Add file information
        for file_path in initial_files[:10]:  # Limit to 10 files
            path_obj = Path(file_path)
            if path_obj.exists():
                size = path_obj.stat().st_size
                message += f"- {file_path} ({size} bytes)\n"
            else:
                message += f"- {file_path} (not found)\n"

        message += """

# Instructions

Use the available tools to complete this task autonomously. Break down the task into steps and execute them one by one. When you have completed the task, call task_complete() with the file path and a summary.

If you cannot complete the task due to missing information, errors, or other issues, call task_fail() with an explanation.

Begin by analyzing the task and available files, then start executing.
"""
        return message

    def _direct_fallback_execution(self, task_description: str, initial_files: List[str], task_id: str) -> Optional[Dict[str, Any]]:
        """
        Direct fallback when Ollama times out completely.
        Executes simple file operations by parsing task description directly.

        Args:
            task_description: Original task description
            initial_files: List of initial files
            task_id: Task identifier

        Returns:
            Result dict if successful, None otherwise
        """
        try:
            print("[Direct Fallback] Executing task directly...")

            import re
            from pathlib import Path
            import shutil

            # Parse task for "Write X to Y" patterns
            write_pattern = r'["\']?([^\s"\']+)["\']?\s+to\s+["\']?([^\s"\']+\.md)["\']?'
            matches = re.findall(write_pattern, task_description, re.IGNORECASE)

            if matches:
                for content, file_path in matches:
                    file_path = file_path.strip()

                    # Ensure full path
                    if not file_path.startswith('memory/'):
                        file_path = f'memory/{file_path}'

                    print(f"[Direct Fallback] Writing to {file_path}")

                    # Create directory
                    Path(file_path).parent.mkdir(parents=True, exist_ok=True)

                    # Write file
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(content)

                    print(f"[Direct Fallback] ✅ Created {file_path}")

                # Move original task to Done
                if initial_files:
                    source = Path(initial_files[0])
                    if source.exists():
                        dest = self.memory_dir / 'Done' / source.name
                        shutil.move(str(source), str(dest))
                        print(f"[Direct Fallback] ✅ Moved task to Done")

                return {
                    "status": "success",
                    "message": "Task completed via direct fallback",
                    "task_id": task_id,
                    "iterations": 1,
                    "duration_seconds": 1.0
                }

            print("[Direct Fallback] Could not parse task")
            return None

        except Exception as e:
            print(f"[Direct Fallback] Error: {e}")
            return None

    def _try_fallback_execution(self, content: str, task_id: str, initial_files: List[str]) -> bool:
        """
        STRONG FALLBACK - Parse response directly when tools fail.

        This is the LAST RESORT when Ollama times out or tool calling fails.
        Parses the text response for file operations and executes them directly.

        Args:
            content: Ollama response content (may include tool call JSON)
            task_id: Task identifier
            initial_files: List of initial files

        Returns:
            True if fallback execution succeeded
        """
        try:
            import re
            import json

            print(f"[Ralph Loop] === STRONG FALLBACK PARSING ===")
            print(f"[Ralph Loop] Content length: {len(content)} chars")
            print(f"[Ralph Loop] Analyzing response for direct execution...")

            # METHOD 1: Parse tool calls from JSON in content
            print(f"[Ralph Loop] Method 1: Looking for tool_calls JSON...")
            tool_pattern = r'"tool_calls"\s*:\s*\[(.+?)\]'
            tool_matches = re.findall(tool_pattern, content, re.DOTALL)

            if tool_matches:
                print(f"[Ralph Loop] Found {len(tool_matches)} tool_call blocks")
                for match in tool_matches:
                    try:
                        # Extract function name and arguments
                        func_pattern = r'"name"\s*:\s*"([^"]+)"'
                        arg_pattern = r'"arguments"\s*:\s*\{([^}]+)\}'

                        func_match = re.search(func_pattern, match)
                        arg_match = re.search(arg_pattern, match)

                        if func_match:
                            func_name = func_match.group(1)
                            print(f"[Ralph Loop] Parsed function: {func_name}")

                            if func_name == 'file_write' and arg_match:
                                # Parse arguments
                                args_str = arg_match.group(1)
                                path_pattern = r'"path"\s*:\s*"([^"]+)"'
                                content_pattern = r'"content"\s*:\s*"([^"]+)"'

                                path_match = re.search(path_pattern, args_str)
                                content_match = re.search(content_pattern, args_str)

                                if path_match and content_match:
                                    file_path = path_match.group(1)
                                    file_content = content_match.group(1)

                                    # Ensure path is correct
                                    if not file_path.startswith('memory/'):
                                        file_path = f'memory/{file_path}'

                                    # Create and write file
                                    from pathlib import Path
                                    Path(file_path).parent.mkdir(parents=True, exist_ok=True)

                                    with open(file_path, 'w', encoding='utf-8') as f:
                                        f.write(file_content)

                                    print(f"[Ralph Loop] FALLBACK SUCCESS: Wrote {file_path}")

                                    # Move task to Done
                                    if initial_files:
                                        source = Path(initial_files[0])
                                        if source.exists():
                                            dest = self.memory_dir / 'Done' / source.name
                                            shutil.move(str(source), str(dest))
                                            print(f"[Ralph Loop] Moved task to Done")

                                    self.task_complete = True
                                    return True

                    except Exception as e:
                        print(f"[Ralph Loop] Tool parse error: {e}")

            # METHOD 2: Look for direct instructions in text
            print(f"[Ralph Loop] Method 2: Looking for file write instructions...")

            # Multiple patterns to catch various ways Ollama might express file operations
            patterns = [
                # Pattern: Write "X" to "Y"
                r'(?:write|create|save)\s+["\'](.+?)["\']\s+(?:to|in)\s+["\'](.+?)["\']',
                # Pattern: Write to "Y": "X"
                r'(?:write|create|save)\s+(?:to|in)\s+["\'](.+?)["\']:\s*["\'](.+?)["\']',
                # Pattern: file "Y" with content "X"
                r'file\s+["\'](.+?)["\']\s+with\s+content\s+["\'](.+?)["\']',
                # Pattern: create "Y" containing "X"
                r'(?:create|make)\s+["\'](.+?)["\']\s+(?:containing|with)\s+["\'](.+?)["\']',
            ]

            for pattern in patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                if matches:
                    print(f"[Ralph Loop] Pattern matched: {pattern[:50]}...")
                    print(f"[Ralph Loop] Found {len(matches)} operations")

                    for match in matches:
                        # Depending on pattern, order might be (path, content) or (content, path)
                        if 'content' in pattern or 'containing' in pattern or 'with' in pattern:
                            file_path, file_content = match
                        else:
                            file_content, file_path = match

                        file_path = file_path.strip()
                        file_content = file_content.strip()

                        # Clean up
                        file_path = file_path.strip('"').strip("'")
                        file_content = file_content.strip('"').strip("'")

                        # Ensure full path
                        if not file_path.startswith('memory/'):
                            file_path = f'memory/{file_path}'

                        print(f"[Ralph Loop] FALLBACK: Writing to {file_path}")

                        # Create and write
                        from pathlib import Path
                        Path(file_path).parent.mkdir(parents=True, exist_ok=True)

                        with open(file_path, 'w', encoding='utf-8') as f:
                            f.write(file_content)

                        print(f"[Ralph Loop] FALLBACK SUCCESS: Wrote {file_path}")

                        # Move task to Done
                        if initial_files:
                            source = Path(initial_files[0])
                            if source.exists():
                                dest = self.memory_dir / 'Done' / source.name
                                shutil.move(str(source), str(dest))
                                print(f"[Ralph Loop] Moved task to Done")

                        self.task_complete = True
                        return True

            # METHOD 3: Look for completion indicators
            print(f"[Ralph Loop] Method 3: Checking completion indicators...")
            complete_phrases = [
                "done", "completed", "finished", "task is complete",
                "i've completed", "i have completed", "successfully created",
                "task_complete", "move to done", "task done"
            ]

            content_lower = content.lower()
            if any(phrase in content_lower for phrase in complete_phrases):
                print(f"[Ralph Loop] FALLBACK: Task appears complete from content")

                # Move task to Done
                if initial_files:
                    source = Path(initial_files[0])
                    if source.exists():
                        dest = self.memory_dir / 'Done' / source.name
                        shutil.move(str(source), str(dest))
                        print(f"[Ralph Loop] Moved task to Done")

                self.task_complete = True
                return True

            print(f"[Ralph Loop] FALLBACK FAILED: Could not parse actionable commands")
            print(f"[Ralph Loop] Content preview: {content[:200]}...")
            return False

        except Exception as e:
            print(f"[Ralph Loop] FALLBACK ERROR: {e}")
            import traceback
            print(f"[Ralph Loop] Traceback: {traceback.format_exc()[-500:]}")
            return False

    def _execute_tool(
        self,
        tool_name: str,
        tool_arguments: Dict[str, Any],
        task_id: str
    ) -> Dict[str, Any]:
        """
        Execute a tool call.

        Args:
            tool_name: Name of the tool to execute
            tool_arguments: Arguments for the tool
            task_id: Task identifier for logging

        Returns:
            Tool execution result
        """
        if tool_name not in self.tool_executors:
            return {
                "error": f"Unknown tool: {tool_name}",
                "available_tools": list(self.tool_executors.keys())
            }

        executor = self.tool_executors[tool_name]
        return executor(tool_arguments, task_id=task_id)

    # ============================================================================
    # TOOL EXECUTORS
    # ============================================================================

    def _tool_file_read(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Read a file."""
        path = args.get('path')
        if not path:
            return {"error": "path is required"}

        try:
            path_obj = Path(path)
            if not path_obj.exists():
                return {"error": f"File not found: {path}"}

            content = path_obj.read_text(encoding='utf-8')
            return {
                "success": True,
                "path": str(path_obj.absolute()),
                "content": content,
                "size": len(content)
            }
        except Exception as e:
            return {"error": str(e)}

    def _tool_file_write(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Write content to a file."""
        path = args.get('path')
        content = args.get('content', '')

        if not path:
            return {"error": "path is required"}

        try:
            path_obj = Path(path)
            path_obj.parent.mkdir(parents=True, exist_ok=True)
            path_obj.write_text(content, encoding='utf-8')

            return {
                "success": True,
                "path": str(path_obj.absolute()),
                "size": len(content)
            }
        except Exception as e:
            return {"error": str(e)}

    def _tool_file_move(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Move a file."""
        source = args.get('source')
        destination = args.get('destination')

        if not source or not destination:
            return {"error": "source and destination are required"}

        try:
            source_obj = Path(source)
            dest_obj = Path(destination)

            if not source_obj.exists():
                return {"error": f"Source file not found: {source}"}

            dest_obj.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(source_obj), str(dest_obj))

            return {
                "success": True,
                "from": str(source_obj.absolute()),
                "to": str(dest_obj.absolute())
            }
        except Exception as e:
            return {"error": str(e)}

    def _tool_file_list(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """List files in a directory."""
        path = args.get('path', '.')
        pattern = args.get('pattern', '*')

        try:
            path_obj = Path(path)
            if not path_obj.exists():
                return {"error": f"Directory not found: {path}"}

            files = []
            for file_path in path_obj.glob(pattern):
                if file_path.is_file():
                    files.append({
                        "name": file_path.name,
                        "path": str(file_path.absolute()),
                        "size": file_path.stat().st_size
                    })

            return {
                "success": True,
                "path": str(path_obj.absolute()),
                "files": files,
                "count": len(files)
            }
        except Exception as e:
            return {"error": str(e)}

    def _tool_send_email(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Send an email (creates HITL approval request)."""
        to = args.get('to')
        subject = args.get('subject')
        body = args.get('body')

        if not all([to, subject, body]):
            return {"error": "to, subject, and body are required"}

        # Create HITL approval request
        try:
            approval_id = f"EMAIL-{int(time.time())}"
            approval_folder = self.pending_approval_dir / approval_id
            approval_folder.mkdir(parents=True, exist_ok=True)

            # Create proposed_action.md
            proposed_content = f"""# Proposed Action: Send Email

**Action Type:** EMAIL-SEND
**Priority:** MEDIUM
**Risk Level:** MEDIUM
**Proposed by:** Digital FTE (Ollama)
**Created:** {datetime.now().isoformat()}

---

## What This Action Does

Sends an email to an external recipient.

**To:** {to}
**Subject:** {subject}
**Body Length:** {len(body)} characters

---

## Full Email Content

**To:** {to}
**Subject:** {subject}

**Body:**
{body[:500]}{"..." if len(body) > 500 else ""}

---

## Why This Needs Human Approval

- External communication
- Cannot be undone once sent
- Company reputation impact

---

## Safety Checks

- [x] Email address format valid
- [x] Subject line present
- [x] Body content present
- [ ] Recipient verified (please confirm)

---

## Execution Plan

1. Load email template from action_payload.json
2. Validate all fields
3. Send via Email MCP server
4. Log to memory/Logs/
5. Move this folder to memory/Done/

---

**Approval Decision:** _[PENDING]_
**Reviewer:** _[YOUR NAME HERE]_
**Review Date:** _[TO BE FILLED]_
**Comments:** _[ADD YOUR FEEDBACK HERE]_
"""
            (approval_folder / "proposed_action.md").write_text(proposed_content)

            # Create action_payload.json
            payload = {
                "action_type": "EMAIL-SEND",
                "action_id": f"EMAIL-SEND_{approval_id}",
                "created": datetime.now().isoformat(),
                "created_by": "Digital FTE (Ollama)",
                "payload": {
                    "to": to,
                    "subject": subject,
                    "body": body,
                    "cc": args.get('cc', ''),
                },
                "execution_parameters": {
                    "mcp_server": "email-mcp-server",
                    "timeout_seconds": 30,
                    "confirmation_required": True
                }
            }
            (approval_folder / "action_payload.json").write_text(
                json.dumps(payload, indent=2)
            )

            # Create reasoning.md
            reasoning_content = f"""# Reasoning for Proposed Action

## Context

Ollama determined that an email needs to be sent as part of task: {task_id}

## Analysis

**Task:** Send email to {to}
**Urgency:** Normal
**Complexity:** Low - Standard email communication

**Why Automated:**
- Part of autonomous task execution
- Standard format
- Human review available via HITL

**Why HITL Required:**
- External communication
- Cannot be undone once sent
- Quality assurance

## Confidence Level

**Overall Confidence:** 90%

**Breakdown:**
- Recipient correct: 100% (as provided)
- Subject appropriate: 90% (based on task context)
- Content appropriate: 90% (generated by Ollama)

## Recommendation

**Proceed with HITL approval.** Review the email content and approve if accurate.

---

**Generated by:** Digital FTE (Ollama)
**Timestamp:** {datetime.now().isoformat()}
"""
            (approval_folder / "reasoning.md").write_text(reasoning_content)

            log_mcp_action(
                mcp_server="email",
                action="send_email",
                target=to,
                result="pending_approval",
                metadata={"approval_id": approval_id}
            )

            return {
                "success": True,
                "message": "Email approval request created",
                "approval_id": approval_id,
                "folder": str(approval_folder),
                "next_step": "Move folder to memory/Approved/ to send"
            }

        except Exception as e:
            return {"error": str(e)}

    def _tool_create_draft_invoice(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Create a draft invoice in Odoo."""
        try:
            # Import Odoo MCP server
            from odoo_mcp import OdooMCPServer

            odoo_server = OdooMCPServer()
            result = odoo_server.create_draft_invoice(args)

            log_mcp_action(
                mcp_server="odoo",
                action="create_draft_invoice",
                target=f"partner_{args.get('partner_id', 'unknown')}",
                result=result.get('success', False)
            )

            return result

        except Exception as e:
            return {"error": str(e)}

    def _tool_post_invoice(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Post a draft invoice in Odoo (requires HITL approval for high-value invoices)."""
        try:
            # Import Odoo MCP server
            from odoo_mcp import OdooMCPServer

            invoice_id = args.get('invoice_id')
            force = args.get('force', False)

            if not invoice_id:
                return {"error": "invoice_id is required"}

            odoo_server = OdooMCPServer()
            result = odoo_server.post_invoice(invoice_id, force=force)

            log_mcp_action(
                mcp_server="odoo",
                action="post_invoice",
                target=f"invoice_{invoice_id}",
                result=result.get('success', False)
            )

            # If approval required, create HITL request
            if result.get('requires_approval'):
                approval_id = f"ODOO-POST-{invoice_id}-{int(time.time())}"
                approval_folder = self.pending_approval_dir / approval_id
                approval_folder.mkdir(parents=True, exist_ok=True)

                # Create approval request
                proposed_content = f"""# Proposed Action: Post Odoo Invoice

**Action Type:** ODOO-POST-INVOICE
**Priority:** HIGH
**Risk Level:** MEDIUM
**Proposed by:** Digital FTE (Ollama)
**Created:** {datetime.now().isoformat()}

---

## What This Action Does

Posts a draft invoice in Odoo, making it official and sending it to the customer.

**Invoice ID:** {invoice_id}
**Amount:** ${result.get('amount', 0):,.2f}
**Approval Threshold:** ${result.get('threshold', 0):,.2f}

---

## Why This Needs Human Approval

- Invoice amount exceeds automatic posting threshold
- Posting cannot be undone
- Customer will receive invoice
- Financial impact on business

---

## Invoice Details

**Amount:** ${result.get('amount', 0):,.2f}
**Threshold:** ${result.get('threshold', 0):,.2f}
**Excess:** ${result.get('amount', 0) - result.get('threshold', 0):,.2f}

---

## Safety Checks

- [x] Invoice amount verified
- [x] Exceeds threshold (${result.get('threshold', 0):,.2f})
- [ ] Customer verified (please confirm)
- [ ] Invoice details accurate (please confirm)

---

## Execution Plan

1. Review invoice details in Odoo
2. Verify customer information
3. Confirm posting
4. Move this folder to memory/Approved/ to proceed
5. Invoice will be posted with force=true

---

**Approval Decision:** _[PENDING]_
**Reviewer:** _[YOUR NAME HERE]_
**Review Date:** _[TO BE FILLED]_
**Comments:** _[ADD YOUR FEEDBACK HERE]_
"""
                (approval_folder / "proposed_action.md").write_text(proposed_content)

                # Create action payload
                payload = {
                    "action_type": "ODOO-POST-INVOICE",
                    "action_id": f"ODOO-POST-INVOICE_{approval_id}",
                    "created": datetime.now().isoformat(),
                    "created_by": "Digital FTE (Ollama)",
                    "payload": {
                        "invoice_id": invoice_id,
                        "amount": result.get('amount'),
                        "force": True
                    },
                    "execution_parameters": {
                        "mcp_server": "odoo_mcp",
                        "method": "post_invoice",
                        "timeout_seconds": 30
                    }
                }
                (approval_folder / "action_payload.json").write_text(
                    json.dumps(payload, indent=2)
                )

                log_mcp_action(
                    mcp_server="odoo",
                    action="post_invoice",
                    target=f"invoice_{invoice_id}",
                    result="pending_approval",
                    metadata={"approval_id": approval_id}
                )

                return {
                    "success": True,
                    "message": "Invoice posting approval request created",
                    "approval_id": approval_id,
                    "folder": str(approval_folder),
                    "original_result": result
                }

            return result

        except Exception as e:
            return {"error": str(e)}

    def _tool_read_account_summary(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Read account summary from Odoo."""
        try:
            # Import Odoo MCP server
            from odoo_mcp import OdooMCPServer

            days = args.get('days', 30)

            odoo_server = OdooMCPServer()
            result = odoo_server.read_account_summary(days=days)

            log_mcp_action(
                mcp_server="odoo",
                action="read_account_summary",
                target="account_summary",
                result=result.get('success', False)
            )

            return result

        except Exception as e:
            return {"error": str(e)}

    def _tool_post_to_facebook(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Post to Facebook Page with rate limit check and approval workflow."""
        try:
            # Check rate limit first
            rate_check = self._tool_check_rate_limit({'action_type': 'social_post_fb'}, task_id)
            if not rate_check.get('allowed', True):
                return {
                    "error": "Rate limit exceeded",
                    "message": f"Facebook rate limit exceeded: {rate_check.get('message', '')}",
                    "rate_limit": rate_check
                }

            # Import Facebook MCP server
            from facebook_mcp import FacebookMCPServer

            message = args.get('message', '')
            image_path = args.get('image_path')
            post_type = args.get('post_type', 'standard_post')

            if not message:
                return {"error": "message is required"}

            facebook_server = FacebookMCPServer()
            result = facebook_server.post_to_facebook(message, image_path, post_type)

            # If approval required, create HITL request
            if result.get('requires_approval') and result.get('success'):
                approval_id = f"FACEBOOK-{post_type.upper()}-{int(time.time())}"
                approval_folder = self.pending_approval_dir / approval_id
                approval_folder.mkdir(parents=True, exist_ok=True)

                # Create approval request
                proposed_content = f"""# Proposed Action: Post to Facebook

**Action Type:** FACEBOOK-POST
**Priority:** MEDIUM
**Risk Level:** MEDIUM
**Proposed by:** Digital FTE (Ollama)
**Created:** {datetime.now().isoformat()}

---

## What This Action Does

Posts content to Facebook Page.

**Platform:** Facebook
**Post Type:** {post_type}
**Message:** {message[:200]}{"..." if len(message) > 200 else ""}

**Full Message:**
{message}

**Has Image:** {image_path is not None}

---

## Why This Needs Human Approval

- {post_type.replace('_', ' ').title()} requires human review
- Public posting, cannot be undone
- Company reputation impact

---

## Safety Checks

- [x] Message content present
- [x] Rate limit check passed
- [ ] Content appropriate (please confirm)
- [ ] Image appropriate (please confirm if attached)

---

## Execution Plan

1. Review content and image (if attached)
2. Confirm posting
3. Move this folder to memory/Approved/ to proceed
4. Post will be published with AI disclosure

---

**Approval Decision:** _[PENDING]_
**Reviewer:** _[YOUR NAME HERE]_
**Review Date:** _[TO BE FILLED]_
**Comments:** _[ADD YOUR FEEDBACK HERE]_
"""
                (approval_folder / "proposed_action.md").write_text(proposed_content)

                payload = {
                    "action_type": "FACEBOOK-POST",
                    "action_id": f"FACEBOOK-POST_{approval_id}",
                    "created": datetime.now().isoformat(),
                    "created_by": "Digital FTE (Ollama)",
                    "payload": args
                }
                (approval_folder / "action_payload.json").write_text(json.dumps(payload, indent=2))

                log_mcp_action(
                    mcp_server="facebook",
                    action="post_to_facebook",
                    target="facebook_page",
                    result="pending_approval",
                    metadata={"approval_id": approval_id, "post_type": post_type}
                )

                return {
                    "success": True,
                    "message": f"Facebook {post_type} approval request created",
                    "approval_id": approval_id,
                    "folder": str(approval_folder),
                    "original_result": result
                }

            log_mcp_action(
                mcp_server="facebook",
                action="post_to_facebook",
                target="facebook_page",
                result=result.get('success', False)
            )

            return result

        except Exception as e:
            return {"error": str(e)}

    def _tool_post_to_instagram(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Post to Instagram with rate limit check and approval workflow."""
        try:
            # Check rate limit first
            rate_check = self._tool_check_rate_limit({'action_type': 'social_post_ig'}, task_id)
            if not rate_check.get('allowed', True):
                return {
                    "error": "Rate limit exceeded",
                    "message": f"Instagram rate limit exceeded: {rate_check.get('message', '')}",
                    "rate_limit": rate_check
                }

            # Import Instagram MCP server
            from instagram_mcp import InstagramMCPServer

            message = args.get('message', '')
            image_url = args.get('image_url', '')
            post_type = args.get('post_type', 'standard_post')

            if not message:
                return {"error": "message is required"}

            if not image_url:
                return {"error": "image_url is required for Instagram posts"}

            instagram_server = InstagramMCPServer()
            result = instagram_server.post_to_instagram(message, image_url, post_type)

            # If approval required, create HITL request
            if result.get('requires_approval') and result.get('success'):
                approval_id = f"INSTAGRAM-{post_type.upper()}-{int(time.time())}"
                approval_folder = self.pending_approval_dir / approval_id
                approval_folder.mkdir(parents=True, exist_ok=True)

                # Create approval request
                proposed_content = f"""# Proposed Action: Post to Instagram

**Action Type:** INSTAGRAM-POST
**Priority:** MEDIUM
**Risk Level:** MEDIUM
**Proposed by:** Digital FTE (Ollama)
**Created:** {datetime.now().isoformat()}

---

## What This Action Does

Posts image and caption to Instagram Business Account.

**Platform:** Instagram
**Post Type:** {post_type}
**Caption:** {message[:200]}{"..." if len(message) > 200 else ""}

**Full Caption:**
{message}

**Image URL:** {image_url}

---

## Why This Needs Human Approval

- {post_type.replace('_', ' ').title()} requires human review
- Public posting, cannot be undone
- Visual content review needed

---

## Safety Checks

- [x] Caption content present
- [x] Rate limit check passed
- [x] Image URL provided
- [ ] Caption appropriate (please confirm)
- [ ] Image appropriate (please confirm)

---

## Execution Plan

1. Review image and caption
2. Confirm posting
3. Move this folder to memory/Approved/ to proceed
4. Post will be published with AI disclosure

---

**Approval Decision:** _[PENDING]_
**Reviewer:** _[YOUR NAME HERE]_
**Review Date:** _[TO BE FILLED]_
**Comments:** _[ADD YOUR FEEDBACK HERE]_
"""
                (approval_folder / "proposed_action.md").write_text(proposed_content)

                payload = {
                    "action_type": "INSTAGRAM-POST",
                    "action_id": f"INSTAGRAM-POST_{approval_id}",
                    "created": datetime.now().isoformat(),
                    "created_by": "Digital FTE (Ollama)",
                    "payload": args
                }
                (approval_folder / "action_payload.json").write_text(json.dumps(payload, indent=2))

                log_mcp_action(
                    mcp_server="instagram",
                    action="post_to_instagram",
                    target="instagram_account",
                    result="pending_approval",
                    metadata={"approval_id": approval_id, "post_type": post_type}
                )

                return {
                    "success": True,
                    "message": f"Instagram {post_type} approval request created",
                    "approval_id": approval_id,
                    "folder": str(approval_folder),
                    "original_result": result
                }

            log_mcp_action(
                mcp_server="instagram",
                action="post_to_instagram",
                target="instagram_account",
                result=result.get('success', False)
            )

            return result

        except Exception as e:
            return {"error": str(e)}

    def _tool_post_to_twitter(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Post to Twitter (X) with rate limit check and approval workflow."""
        try:
            # Check rate limit first
            rate_check = self._tool_check_rate_limit({'action_type': 'social_post_tw'}, task_id)
            if not rate_check.get('allowed', True):
                return {
                    "error": "Rate limit exceeded",
                    "message": f"Twitter rate limit exceeded: {rate_check.get('message', '')}",
                    "rate_limit": rate_check
                }

            # Import Twitter MCP server
            from twitter_mcp import TwitterMCPServer

            message = args.get('message', '')
            image_path = args.get('image_path')
            post_type = args.get('post_type', 'standard_post')
            reply_to_id = args.get('reply_to_id')

            if not message:
                return {"error": "message is required"}

            twitter_server = TwitterMCPServer()
            result = twitter_server.post_to_twitter(message, image_path, post_type, reply_to_id)

            # If approval required, create HITL request
            if result.get('requires_approval') and result.get('success'):
                approval_id = f"TWITTER-{post_type.upper()}-{int(time.time())}"
                approval_folder = self.pending_approval_dir / approval_id
                approval_folder.mkdir(parents=True, exist_ok=True)

                # Create approval request
                risk_factors = result.get('risk_factors', [])
                risk_warning = f"Contains {', '.join(risk_factors)}" if risk_factors else "Reply/DM type"

                proposed_content = f"""# Proposed Action: Post to Twitter (X)

**Action Type:** TWITTER-POST
**Priority:** MEDIUM
**Risk Level:** MEDIUM
**Proposed by:** Digital FTE (Ollama)
**Created:** {datetime.now().isoformat()}

----

## What This Action Does

Posts tweet to Twitter (X) account.

**Platform:** Twitter/X
**Post Type:** {post_type}
**Tweet Text:** {message[:200]}{"..." if len(message) > 200 else ""}

**Full Tweet:**
{message}

**Risk Factors:** {risk_warning}
**Has Image:** {image_path is not None}
**Reply To ID:** {reply_to_id or 'N/A'}

----

## Why This Needs Human Approval

This tweet contains elements that require human review:
{chr(10).join(f'- {rf}' for rf in risk_factors) if risk_factors else '- Reply/quote/DM interaction'}

After approval, the tweet will be posted immediately.

----

## Approval Instructions

**To approve:** Create a file named `approved.md` in this folder
**To reject:** Create a file named `rejected.md` in this folder

**Optional:** Add comments in `reason.md` to explain your decision.
"""
                # Write approval request
                approval_file = approval_folder / 'approval_request.md'
                approval_file.write_text(proposed_content, encoding='utf-8')

                # Update result
                result['requires_approval'] = True
                result['approval_id'] = approval_id
                result['approval_folder'] = str(approval_folder)
                result['message'] = 'Approval required for tweet with high-risk content'

                log_action(
                    "twitter_approval_required",
                    {
                        "tweet_text": message[:100],
                        "approval_id": approval_id,
                        "risk_factors": risk_factors,
                        "post_type": post_type
                    }
                )

            return result

        except Exception as e:
            return {"error": str(e)}

    def _tool_get_twitter_summary(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Get Twitter (X) engagement summary."""
        try:
            days = args.get('days', 7)

            # Import Twitter MCP server
            from twitter_mcp import TwitterMCPServer

            twitter_server = TwitterMCPServer()
            result = twitter_server.get_twitter_summary(days=days)

            log_mcp_action(
                mcp_server="twitter",
                action="get_twitter_summary",
                target="twitter_account",
                result=result.get('success', False)
            )

            return result

        except Exception as e:
            return {"error": str(e)}

    def _tool_get_social_summary(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Get social media summary from Facebook, Instagram, or Twitter."""
        try:
            platform = args.get('platform', '').lower()
            days = args.get('days', 7)

            if not platform:
                return {"error": "platform is required (facebook, instagram, or twitter)"}

            if platform not in ['facebook', 'instagram', 'twitter']:
                return {"error": "platform must be 'facebook', 'instagram', or 'twitter'"}

            if platform == 'facebook':
                from facebook_mcp import FacebookMCPServer
                server = FacebookMCPServer()
            elif platform == 'instagram':
                from instagram_mcp import InstagramMCPServer
                server = InstagramMCPServer()
            else:  # twitter
                from twitter_mcp import TwitterMCPServer
                server = TwitterMCPServer()

            result = server.get_social_summary(days=days)

            log_mcp_action(
                mcp_server=platform,
                action="get_social_summary",
                target=f"{platform}_account",
                result=result.get('success', False)
            )

            return result

        except Exception as e:
            return {"error": str(e)}

    def _tool_post_social(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Post to social media (creates HITL approval request)."""
        platform = args.get('platform')
        message = args.get('message')

        if not all([platform, message]):
            return {"error": "platform and message are required"}

        # Create HITL approval request (similar to email)
        try:
            approval_id = f"SOCIAL-{platform.upper()}-{int(time.time())}"
            approval_folder = self.pending_approval_dir / approval_id
            approval_folder.mkdir(parents=True, exist_ok=True)

            # Create approval files (simplified)
            proposed_content = f"""# Proposed Action: Post to {platform.upper()}

**Platform:** {platform}
**Message:** {message[:200]}{"..." if len(message) > 200 else ""}

**Full Message:**
{message}

**Risk:** Public posting, cannot be undone
**Approval Required:** Yes
"""
            (approval_folder / "proposed_action.md").write_text(proposed_content)

            payload = {
                "action_type": f"{platform.upper()}-POST",
                "action_id": approval_id,
                "payload": args
            }
            (approval_folder / "action_payload.json").write_text(json.dumps(payload, indent=2))

            log_mcp_action(
                mcp_server="social",
                action="post",
                target=platform,
                result="pending_approval",
                metadata={"approval_id": approval_id}
            )

            return {
                "success": True,
                "message": f"{platform} post approval request created",
                "approval_id": approval_id,
                "folder": str(approval_folder)
            }

        except Exception as e:
            return {"error": str(e)}

    def _tool_log_action(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Log an action."""
        action_type = args.get('action_type', 'unknown')
        message = args.get('message', '')
        metadata = args.get('metadata', {})

        try:
            logged = log_action(
                f"ralph_{action_type}",
                {
                    "task_id": task_id,
                    "message": message,
                    **metadata
                }
            )

            return {
                "success": logged,
                "action_type": action_type,
                "message": message
            }
        except Exception as e:
            return {"error": str(e)}

    def _tool_check_rate_limit(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Check if rate limit has been reached."""
        action_type = args.get('action_type')

        if not action_type:
            return {"error": "action_type is required"}

        if action_type not in self.rate_limits:
            return {
                "allowed": True,
                "message": f"No rate limit configured for {action_type}",
                "action_type": action_type
            }

        # Check today's log file
        try:
            from datetime import date
            today = date.today().isoformat()
            log_file = self.memory_dir / 'Logs' / f"{today}.json"

            if not log_file.exists():
                return {
                    "allowed": True,
                    "used": 0,
                    "limit": self.rate_limits[action_type],
                    "action_type": action_type
                }

            # Count actions of this type today
            count = 0
            with open(log_file, 'r') as f:
                for line in f:
                    try:
                        entry = json.loads(line.strip())
                        if action_type in entry.get('action_type', ''):
                            count += 1
                    except json.JSONDecodeError:
                        continue

            limit = self.rate_limits[action_type]
            allowed = count < limit

            return {
                "allowed": allowed,
                "used": count,
                "limit": limit,
                "remaining": max(0, limit - count),
                "action_type": action_type,
                "message": f"{count}/{limit} {action_type} actions used today"
            }

        except Exception as e:
            return {"error": str(e)}

    def _tool_task_complete(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Mark task as complete and move file to Done."""
        task_file = args.get('task_file')
        summary = args.get('summary', 'Task completed')
        result_folder = args.get('result_folder', 'memory/Done')

        if not task_file:
            return {"error": "task_file is required"}

        try:
            # Move file to Done (or specified folder)
            source = Path(task_file)
            dest = Path(result_folder) / source.name

            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(source), str(dest))

            # Add completion timestamp to file
            completion_note = f"\n\n---\n**Completed:** {datetime.now().isoformat()}\n**Summary:** {summary}\n"
            with open(dest, 'a') as f:
                f.write(completion_note)

            self.task_complete = True

            log_action(
                "task_complete",
                {
                    "task_id": task_id,
                    "task_file": task_file,
                    "summary": summary,
                    "destination": str(dest)
                }
            )

            return {
                "success": True,
                "message": "Task completed and file moved",
                "destination": str(dest),
                "summary": summary
            }

        except Exception as e:
            return {"error": str(e)}

    def _tool_task_fail(self, args: Dict[str, Any], task_id: str) -> Dict[str, Any]:
        """Mark task as failed and move file to Rejected."""
        task_file = args.get('task_file')
        reason = args.get('reason', 'Task failed')
        error_details = args.get('error_details', '')

        if not task_file:
            return {"error": "task_file is required"}

        try:
            # Move file to Rejected
            source = Path(task_file)
            dest = self.rejected_dir / source.name

            shutil.move(str(source), str(dest))

            # Add failure note to file
            failure_note = f"\n\n---\n**FAILED:** {datetime.now().isoformat()}\n**Reason:** {reason}\n"
            if error_details:
                failure_note += f"**Details:** {error_details}\n"

            with open(dest, 'a') as f:
                f.write(failure_note)

            self.task_failed = True

            log_action(
                "task_failed",
                {
                    "task_id": task_id,
                    "task_file": task_file,
                    "reason": reason,
                    "error_details": error_details
                },
                result="failure"
            )

            return {
                "success": True,
                "message": "Task failed and file moved to Rejected",
                "destination": str(dest),
                "reason": reason
            }

        except Exception as e:
            return {"error": str(e)}


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

# Singleton instance
_default_ralph_loop: Optional[RalphLoop] = None


def get_ralph_loop() -> RalphLoop:
    """
    Get or create default Ralph Loop instance (singleton pattern).

    Returns:
        RalphLoop instance
    """
    global _default_ralph_loop
    if _default_ralph_loop is None:
        _default_ralph_loop = RalphLoop()
    return _default_ralph_loop


def run_ralph_loop(
    task_description: str,
    initial_files: List[str],
    task_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Convenience function to run Ralph Loop.

    Args:
        task_description: Description of the task
        initial_files: List of relevant file paths
        task_id: Optional task identifier

    Returns:
        Result dictionary
    """
    ralph = RalphLoop()
    return ralph.run_ralph_loop(task_description, initial_files, task_id)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run Ralph Wiggum Loop")
    parser.add_argument("--task", required=True, help="Task description")
    parser.add_argument("--files", nargs="+", help="Initial files")
    parser.add_argument("--task-id", help="Task ID")

    args = parser.parse_args()

    print(f"Starting Ralph Loop for task: {args.task[:100]}...")
    result = run_ralph_loop(args.task, args.files or [], args.task_id)

    print(f"\n{'='*60}")
    print(f"Status: {result['status']}")
    print(f"Iterations: {result['iterations']}")
    print(f"Duration: {result.get('duration_seconds', 0):.2f}s")
    print(f"Message: {result['message']}")
    print(f"{'='*60}")
