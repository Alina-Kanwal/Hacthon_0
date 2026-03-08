#!/usr/bin/env python3
"""
Logging Middleware – Gold Tier

Logs every Ollama + MCP action to JSON files.
Provides decorator and wrapper functions for automatic logging.

Log Format: memory/Logs/YYYY-MM-DD.json (one JSON object per line)

Captures:
- All Ollama API calls
- All MCP server actions (email, LinkedIn, Odoo, etc.)
- Timestamps, duration, success/failure
- Token usage, model info
- Action metadata
"""

import os
import sys
import json
import time
import functools
import traceback
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, Callable
from threading import Lock
from collections import defaultdict

# Try to load environment variables
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / '.env'
    load_dotenv(env_path)
except ImportError:
    pass


class LoggingMiddleware:
    """
    Centralized logging middleware for all Gold Tier actions.

    Thread-safe, automatic log rotation by date.
    """

    def __init__(self, logs_dir: Optional[str] = None):
        """
        Initialize logging middleware.

        Args:
            logs_dir: Directory for log files (default: memory/Logs)
        """
        self.logs_dir = Path(logs_dir or os.getenv('LOG_DIR', 'memory/Logs'))
        self.logs_dir.mkdir(parents=True, exist_ok=True)

        # Thread-safe writing
        self._lock = Lock()

        # In-memory cache for today's log path
        self._current_log_path: Optional[Path] = None
        self._current_date: Optional[str] = None

        # Statistics
        self._stats = defaultdict(int)
        self._errors = defaultdict(list)

    def _get_log_path(self) -> Path:
        """
        Get log file path for today.

        Returns:
            Path to today's log file (YYYY-MM-DD.json)
        """
        today = datetime.now().strftime("%Y-%m-%d")

        # Check if we need to update the path
        if self._current_date != today:
            with self._lock:
                self._current_date = today
                self._current_log_path = self.logs_dir / f"{today}.json"

        return self._current_log_path

    def _write_log(self, entry: Dict[str, Any]) -> bool:
        """
        Write log entry to today's log file.

        Args:
            entry: Log entry dictionary

        Returns:
            True if successful, False otherwise
        """
        try:
            log_path = self._get_log_path()

            # Ensure entry has timestamp
            if 'timestamp' not in entry:
                entry['timestamp'] = datetime.now().isoformat()

            # Thread-safe write
            with self._lock:
                with open(log_path, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(entry, ensure_ascii=False) + '\n')

            return True

        except Exception as e:
            print(f"⚠️ Failed to write log: {e}", file=sys.stderr)
            return False

    def log_action(
        self,
        action_type: str,
        details: Dict[str, Any],
        result: str = "success",
        duration_seconds: Optional[float] = None,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Log an action to today's log file.

        Args:
            action_type: Type of action (e.g., "ollama_call", "email_send")
            details: Action-specific details
            result: Result status ("success", "failure", "partial")
            duration_seconds: How long the action took
            error: Error message if failed
            metadata: Additional metadata

        Returns:
            True if logged successfully
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            "action_type": action_type,
            "result": result,
            "details": details,
        }

        if duration_seconds is not None:
            entry["duration_seconds"] = round(duration_seconds, 3)

        if error:
            entry["error"] = error

        if metadata:
            entry["metadata"] = metadata

        # Update statistics
        self._stats[f"{action_type}_{result}"] += 1

        if result == "failure" and error:
            self._errors[action_type].append({
                "error": error,
                "timestamp": entry["timestamp"]
            })

        return self._write_log(entry)

    def get_stats(self) -> Dict[str, Any]:
        """Get logging statistics."""
        return {
            "total_logs": sum(self._stats.values()),
            "by_type": dict(self._stats),
            "errors": {k: len(v) for k, v in self._errors.items()}
        }

    def get_errors(self, action_type: Optional[str] = None) -> list:
        """
        Get recent errors.

        Args:
            action_type: Filter by action type (None = all)

        Returns:
            List of error entries
        """
        if action_type:
            return self._errors.get(action_type, [])
        return list(self._errors.items())

    def clear_errors(self):
        """Clear error cache."""
        self._errors.clear()


# Singleton instance
_default_middleware: Optional[LoggingMiddleware] = None


def get_logging_middleware() -> LoggingMiddleware:
    """Get or create default logging middleware instance."""
    global _default_middleware
    if _default_middleware is None:
        _default_middleware = LoggingMiddleware()
    return _default_middleware


# Convenience function
def log_action(
    action_type: str,
    details: Dict[str, Any],
    result: str = "success",
    duration_seconds: Optional[float] = None,
    error: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> bool:
    """Convenience function for logging actions."""
    middleware = get_logging_middleware()
    return middleware.log_action(
        action_type, details, result, duration_seconds, error, metadata
    )


def log_ollama_call(
    model: str,
    prompt: str,
    response: str,
    token_count: int = 0,
    duration_seconds: float = 0,
    tool_calls: Optional[list] = None,
    **kwargs
) -> bool:
    """
    Log an Ollama API call.

    Args:
        model: Model name
        prompt: User prompt
        response: Model response
        token_count: Estimated token count
        duration_seconds: How long the call took
        tool_calls: List of tool calls made
        **kwargs: Additional metadata
    """
    details = {
        "model": model,
        "prompt_length": len(prompt),
        "response_length": len(response),
        "token_count": token_count,
    }

    if tool_calls:
        details["tool_calls"] = tool_calls

    details.update(kwargs)

    return log_action(
        action_type="ollama_call",
        details=details,
        duration_seconds=duration_seconds
    )


def log_mcp_action(
    mcp_server: str,
    action: str,
    target: str,
    result: str = "success",
    duration_seconds: float = 0,
    approval_status: Optional[str] = None,
    **kwargs
) -> bool:
    """
    Log an MCP server action.

    Args:
        mcp_server: MCP server name (email, linkedin, odoo)
        action: Action performed (send_email, post_linkedin, etc.)
        target: Target (email address, URL, etc.)
        result: Result status
        duration_seconds: How long the action took
        approval_status: HITL approval status
        **kwargs: Additional metadata
    """
    details = {
        "mcp_server": mcp_server,
        "action": action,
        "target": target,
    }

    if approval_status:
        details["approval_status"] = approval_status

    details.update(kwargs)

    return log_action(
        action_type=f"mcp_{mcp_server}_{action}",
        details=details,
        result=result,
        duration_seconds=duration_seconds
    )


def log_hitl_approval(
    action_type: str,
    action_id: str,
    approved: bool,
    approved_by: str,
    duration_seconds: Optional[float] = None,
    **kwargs
) -> bool:
    """
    Log a HITL approval decision.

    Args:
        action_type: Type of action requiring approval
        action_id: Unique action identifier
        approved: Whether approved
        approved_by: Who approved (human/system)
        duration_seconds: How long approval took
        **kwargs: Additional metadata
    """
    details = {
        "action_type": action_type,
        "action_id": action_id,
        "approved": approved,
        "approved_by": approved_by,
    }

    details.update(kwargs)

    return log_action(
        action_type="hitl_approval",
        details=details,
        result="approved" if approved else "rejected",
        duration_seconds=duration_seconds
    )


def log_task_processing(
    task_id: str,
    task_type: str,
    source: str,
    result: str,
    routing_decision: str,
    duration_seconds: float,
    priority: Optional[int] = None,
    **kwargs
) -> bool:
    """
    Log a task processing event.

    Args:
        task_id: Unique task identifier
        task_type: Type of task (email, whatsapp, etc.)
        source: Source (inbox, watcher, etc.)
        result: Processing result
        routing_decision: Where it was routed
        duration_seconds: How long processing took
        priority: Task priority (1-10)
        **kwargs: Additional metadata
    """
    details = {
        "task_id": task_id,
        "task_type": task_type,
        "source": source,
        "routing_decision": routing_decision,
    }

    if priority is not None:
        details["priority"] = priority

    details.update(kwargs)

    return log_action(
        action_type="task_processing",
        details=details,
        result=result,
        duration_seconds=duration_seconds
    )


# Decorators for automatic logging

def log_execution(action_type: str = None):
    """
    Decorator to automatically log function execution.

    Args:
        action_type: Custom action type (default: function name)

    Usage:
        @log_execution("my_custom_action")
        def my_function():
            ...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            action = action_type or func.__name__

            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time

                log_action(
                    action_type=action,
                    details={
                        "function": func.__name__,
                        "args": str(args)[:200],  # Truncate long args
                        "kwargs": str(kwargs)[:200],
                    },
                    result="success",
                    duration_seconds=duration
                )

                return result

            except Exception as e:
                duration = time.time() - start_time

                log_action(
                    action_type=action,
                    details={
                        "function": func.__name__,
                        "args": str(args)[:200],
                        "kwargs": str(kwargs)[:200],
                    },
                    result="failure",
                    duration_seconds=duration,
                    error=str(e),
                    metadata={"traceback": traceback.format_exc()}
                )

                raise

        return wrapper
    return decorator


def log_ollama(func: Callable) -> Callable:
    """
    Decorator for Ollama call functions.

    Automatically logs model, prompts, and responses.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()

        try:
            # Extract common parameters
            model = kwargs.get('model', 'llama3.2')
            messages = kwargs.get('messages', [])
            prompt = messages[-1].get('content', '') if messages else ''

            result = func(*args, **kwargs)

            duration = time.time() - start_time

            # Extract response
            if hasattr(result, 'content'):
                response = result.content
            elif isinstance(result, dict):
                response = result.get('content', str(result))
            else:
                response = str(result)

            log_ollama_call(
                model=model,
                prompt=prompt,
                response=response[:500],  # Truncate long responses
                duration_seconds=duration,
                metadata={
                    "function": func.__name__,
                    "messages_count": len(messages)
                }
            )

            return result

        except Exception as e:
            duration = time.time() - start_time

            log_action(
                action_type="ollama_call",
                details={
                    "function": func.__name__,
                    "model": kwargs.get('model', 'unknown'),
                },
                result="failure",
                duration_seconds=duration,
                error=str(e)
            )

            raise

    return wrapper


def log_mcp(mcp_server: str):
    """
    Decorator for MCP server functions.

    Automatically logs MCP actions.

    Args:
        mcp_server: MCP server name (email, linkedin, odoo)

    Usage:
        @log_mcp("email")
        def send_email(...):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()

            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time

                # Extract target from args/kwargs
                target = kwargs.get('to', kwargs.get('recipient', 'unknown'))

                log_mcp_action(
                    mcp_server=mcp_server,
                    action=func.__name__,
                    target=target,
                    result="success",
                    duration_seconds=duration
                )

                return result

            except Exception as e:
                duration = time.time() - start_time

                # Extract target from args/kwargs
                target = kwargs.get('to', kwargs.get('recipient', 'unknown'))

                log_mcp_action(
                    mcp_server=mcp_server,
                    action=func.__name__,
                    target=target,
                    result="failure",
                    duration_seconds=duration,
                    error=str(e)
                )

                raise

        return wrapper
    return decorator


if __name__ == "__main__":
    # Test logging middleware
    print("Testing Logging Middleware...")

    middleware = LoggingMiddleware()

    # Test various log types
    log_action("test_action", {"test": "data"}, duration_seconds=1.23)
    log_ollama_call("llama3.2", "Hello", "Hi there!", 50, 0.5)
    log_mcp_action("email", "send", "test@example.com", duration_seconds=2.1)
    log_hitl_approval("EMAIL-SEND", "test-id", True, "human")

    # Test decorator
    @log_execution("decorated_function")
    def test_function(x, y):
        return x + y

    result = test_function(5, 3)
    print(f"✅ Test result: {result}")

    # Get stats
    stats = middleware.get_stats()
    print(f"📊 Stats: {json.dumps(stats, indent=2)}")

    print(f"✅ Logs written to: {middleware._get_log_path()}")
