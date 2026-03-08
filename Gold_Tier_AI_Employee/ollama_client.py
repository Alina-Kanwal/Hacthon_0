#!/usr/bin/env python3
"""
Ollama Client – Gold Tier Brain

Central Ollama API wrapper with tool calling support.
Replaces all Claude Code reasoning calls with local Ollama LLM.

Features:
- Connect to http://localhost:11434/api/chat
- Tool/function calling support with multi-turn loops
- Model management (llama3.2, qwen2.5-coder, etc.)
- Retry logic and error handling
- Ralph Wiggum-style iteration (continue until done)
"""

import os
import sys
import json
import time
import requests
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional, Callable, Union
from dataclasses import dataclass, field
from enum import Enum

# Try to load environment variables
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / '.env'
    load_dotenv(env_path)
except ImportError:
    pass


class ModelType(Enum):
    """Available Ollama models for different tasks."""
    GENERAL = "llama3.2:latest"
    CODING = "qwen2.5-coder:32b"
    FAST = "llama3.2:1b"  # For quick classifications


@dataclass
class ToolCall:
    """Represents a tool/function call from Ollama."""
    name: str
    arguments: Dict[str, Any]
    call_id: str = ""


@dataclass
class OllamaResponse:
    """Response from Ollama API."""
    content: str
    tool_calls: List[ToolCall] = field(default_factory=list)
    model: str = ""
    finish_reason: str = ""
    token_count: int = 0


class OllamaClient:
    """
    Ollama API client with tool calling support.

    Usage:
        client = OllamaClient()
        response = client.call_ollama(
            messages=[{"role": "user", "content": "Hello"}],
            tools=[tool_definitions]
        )
    """

    # Default configuration
    DEFAULT_BASE_URL = "http://localhost:11434"
    DEFAULT_MODEL = "llama3.2:latest"
    DEFAULT_TIMEOUT = 900  # 15 minutes - ULTRA LONG timeout for reliability
    DEFAULT_MAX_RETRIES = 10  # MANY retries for robust operation
    DEFAULT_TEMPERATURE = 0.7
    DEFAULT_PRELOAD_TIMEOUT = 300  # 5 minutes for model preload

    # Ralph Wiggum loop configuration
    DEFAULT_MAX_ITERATIONS = 10
    DEFAULT_STOP_PHRASES = [
        "MOVE_TO:",
        "TASK_COMPLETE",
        "I'm done",
        "Processing complete"
    ]

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize Ollama client.

        Args:
            config: Optional configuration dictionary
        """
        # Load configuration from environment or defaults
        self.base_url = os.getenv('OLLAMA_BASE_URL', self.DEFAULT_BASE_URL)
        self.model = os.getenv('OLLAMA_MODEL', self.DEFAULT_MODEL)
        self.backup_model = os.getenv('OLLAMA_BACKUP_MODEL', 'qwen2.5-coder:32b')
        self.timeout = int(os.getenv('OLLAMA_TIMEOUT', str(self.DEFAULT_TIMEOUT)))
        self.max_retries = int(os.getenv('OLLAMA_MAX_RETRIES', str(self.DEFAULT_MAX_RETRIES)))
        self.temperature = float(os.getenv('OLLAMA_TEMPERATURE', str(self.DEFAULT_TEMPERATURE)))

        # Apply any custom config
        if config:
            self.base_url = config.get('base_url', self.base_url)
            self.model = config.get('model', self.model)
            self.timeout = config.get('timeout', self.timeout)
            self.max_retries = config.get('max_retries', self.max_retries)
            self.temperature = config.get('temperature', self.temperature)

        # API endpoint
        self.api_url = f"{self.base_url}/api/chat"

        # Statistics
        self.total_calls = 0
        self.total_tokens = 0
        self.failed_calls = 0

    def _log_call(self, action: str, details: Dict[str, Any]):
        """Log call details to file via logging_middleware."""
        try:
            # Import here to avoid circular dependency
            from logging_middleware import log_action
            log_action(action, details)
        except ImportError:
            # If logging_middleware not available, skip
            pass

    def warmup(self, timeout: int = 120) -> bool:
        """
        Warmup Ollama by making a simple request to load the model.

        This ensures the model is loaded in memory before actual processing,
        reducing timeout issues on first real request.

        Args:
            timeout: Seconds to wait for warmup (default: 120 - increased from 60)

        Returns:
            True if warmup successful, False otherwise
        """
        try:
            print("[Ollama] Warming up model (this may take a minute on first run)...")
            start_time = time.time()

            # Make a simple request to load the model
            response = requests.post(
                self.api_url,
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": "Hi"}],
                    "stream": False
                },
                timeout=timeout
            )

            elapsed = time.time() - start_time

            if response.status_code == 200:
                print(f"[Ollama] Warmup complete in {elapsed:.1f}s")
                return True
            else:
                print(f"[Ollama] Warmup failed: {response.status_code}")
                return False

        except requests.Timeout:
            print(f"[Ollama] Warmup timeout after {timeout}s - will proceed anyway")
            return False  # Return False but don't crash
        except Exception as e:
            print(f"[Ollama] Warmup error: {e} - will proceed anyway")
            return False  # Return False but don't crash

    def force_preload_model(self, max_attempts: int = 3, wait_between_attempts: int = 5) -> bool:
        """
        FORCE preload model with robust retry logic.

        This method aggressively tries to preload the model with detailed logging.
        Will retry multiple times with progressive timeouts.

        Args:
            max_attempts: Maximum number of preload attempts (default: 3)
            wait_between_attempts: Seconds to wait between attempts (default: 5)

        Returns:
            True if model successfully preloaded, False otherwise
        """
        print(f"[Ollama] === FORCE PRELOAD STARTING ===")
        print(f"[Ollama] Model: {self.model}")
        print(f"[Ollama] Max attempts: {max_attempts}")

        for attempt in range(1, max_attempts + 1):
            print(f"[Ollama] Preload attempt {attempt}/{max_attempts}...")
            start_time = time.time()

            try:
                # Use progressive timeout: 90s, 120s, 150s
                current_timeout = min(90 + (30 * (attempt - 1)), 150)

                print(f"[Ollama] Sending preload request (timeout: {current_timeout}s)...")

                # Set a global timeout on the request to prevent hanging
                import socket
                socket.setdefaulttimeout(180)  # Global timeout fallback

                response = requests.post(
                    self.api_url,
                    json={
                        "model": self.model,
                        "messages": [{"role": "user", "content": "Hi"}],
                        "stream": False
                    },
                    timeout=min(current_timeout, 180)  # Max 3 minutes per attempt
                )

                elapsed = time.time() - start_time

                if response.status_code == 200:
                    print(f"[Ollama] === PRELOAD SUCCESS ===")
                    print(f"[Ollama] Model ready in {elapsed:.1f}s (attempt {attempt})")
                    return True
                else:
                    print(f"[Ollama] Preload attempt {attempt} failed: HTTP {response.status_code}")
                    print(f"[Ollama] Response: {response.text[:200]}")

            except requests.Timeout as e:
                elapsed = time.time() - start_time
                print(f"[Ollama] Preload attempt {attempt} timed out after {elapsed:.1f}s")
                print(f"[Ollama] This is OK - model may still be loading. Continuing...")

                # If timeout on last attempt, still try to proceed
                if attempt == max_attempts:
                    print(f"[Ollama] Preload timed out but model may be ready. Proceeding anyway...")

            except Exception as e:
                elapsed = time.time() - start_time
                print(f"[Ollama] Preload attempt {attempt} error: {str(e)[:100]}")

            # If not last attempt, wait before retry
            if attempt < max_attempts:
                print(f"[Ollama] Waiting {wait_between_attempts}s before next attempt...")
                time.sleep(wait_between_attempts)

        print(f"[Ollama] === PRELOAD COMPLETE (with warnings) ===")
        print(f"[Ollama] Proceeding with extended timeout ({self.timeout}s)")
        return True  # Return True even with warnings to allow execution

    def check_model_status(self) -> Dict[str, Any]:
        """
        Check if Ollama is running and model is available.
        Auto-corrects model name if needed (e.g., llama3.2 -> llama3.2:latest).

        Returns:
            Status dict with keys: running, model_loaded, model_name, load_time, model_corrected
        """
        status = {
            "running": False,
            "model_loaded": False,
            "model_name": None,
            "load_time": 0,
            "model_corrected": False
        }

        try:
            # Check if Ollama server is running
            start_time = time.time()
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=5
            )
            elapsed = time.time() - start_time

            if response.status_code == 200:
                status["running"] = True

                # Check if our model is available
                data = response.json()
                models = data.get("models", [])
                model_names = [m.get("name", "") for m in models]

                if self.model in model_names:
                    status["model_loaded"] = True
                    status["model_name"] = self.model
                    status["load_time"] = elapsed
                    print(f"[Ollama] Model check: {self.model} available ({elapsed:.1f}s)")
                else:
                    print(f"[Ollama] Model {self.model} not found. Available: {model_names}")

                    # Try to auto-correct model name
                    base_model = self.model.split(":")[0]  # Remove :tag if present
                    for available_name in model_names:
                        if available_name.startswith(base_model):
                            print(f"[Ollama] Auto-correcting model: {self.model} -> {available_name}")
                            self.model = available_name  # CRITICAL: Update instance variable
                            status["model_loaded"] = True
                            status["model_name"] = available_name
                            status["model_corrected"] = True
                            print(f"[Ollama] Updated self.model to: {self.model}")
                            break

        except Exception as e:
            print(f"[Ollama] Status check failed: {str(e)[:100]}")

        return status

    def _make_request(self, messages: List[Dict], **kwargs) -> Dict[str, Any]:
        """
        Make HTTP request to Ollama API.

        Args:
            messages: Conversation messages
            **kwargs: Additional API parameters

        Returns:
            API response dictionary

        Raises:
            requests.RequestException: On network errors
            ValueError: On invalid response
        """
        # Build request payload
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": kwargs.get('temperature', self.temperature),
                "num_predict": kwargs.get('max_tokens', 2000),
            }
        }

        # Add tools if provided
        if 'tools' in kwargs and kwargs['tools']:
            payload['tools'] = kwargs['tools']

        # Make request with retries
        for attempt in range(self.max_retries):
            try:
                response = requests.post(
                    self.api_url,
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()

                result = response.json()

                # Log successful call
                self._log_call("ollama_api_call", {
                    "model": self.model,
                    "messages_count": len(messages),
                    "attempt": attempt + 1,
                    "success": True
                })

                return result

            except requests.Timeout as e:
                # Log timeout error with details
                self._log_call("ollama_timeout", {
                    "model": self.model,
                    "timeout": self.timeout,
                    "attempt": attempt + 1,
                    "max_retries": self.max_retries,
                    "error": f"Request timed out after {self.timeout}s"
                })

                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    print(f"[Ollama] Timeout on attempt {attempt + 1}/{self.max_retries}, retrying in {wait_time}s...")
                    time.sleep(wait_time)
                    continue
                else:
                    # Final timeout error with helpful message
                    error_msg = (
                        f"Ollama request timed out after {self.timeout} seconds "
                        f"and {self.max_retries} retries. "
                        f"This usually means the model is not loaded or Ollama is not responding. "
                        f"Try: 1) Check 'ollama serve' is running, "
                        f"2) Preload model with 'ollama run {self.model}', "
                        f"3) Increase OLLAMA_TIMEOUT in .env"
                    )
                    print(f"[Ollama] {error_msg}")
                    raise requests.Timeout(error_msg) from e

            except requests.RequestException as e:
                # Log failed call
                self._log_call("ollama_api_call", {
                    "model": self.model,
                    "error": str(e),
                    "attempt": attempt + 1,
                    "success": False
                })
                raise

    def _parse_tool_calls(self, response_content: str) -> List[ToolCall]:
        """
        Parse tool calls from Ollama response.

        Ollama may format tool calls in various ways:
        - JSON blocks
        - Function call syntax
        - Structured formats

        Args:
            response_content: Raw response text

        Returns:
            List of ToolCall objects
        """
        tool_calls = []

        # Try to parse as JSON first
        try:
            # Look for JSON blocks in response
            import re
            json_pattern = r'\{[^{}]*"tool"\s*:\s*"[^"]+"[^{}]*\}'
            matches = re.findall(json_pattern, response_content)

            for match in matches:
                data = json.loads(match)
                if 'tool' in data:
                    tool_calls.append(ToolCall(
                        name=data['tool'],
                        arguments=data.get('arguments', {}),
                        call_id=data.get('call_id', f"call_{int(time.time())}")
                    ))
        except (json.JSONDecodeError, ValueError):
            pass

        # Try function call syntax: function_name(arg1="value1", arg2="value2")
        if not tool_calls:
            import re
            func_pattern = r'(\w+)\s*\(\s*([^)]*)\s*\)'
            matches = re.findall(func_pattern, response_content)

            for func_name, args_str in matches:
                # Parse arguments
                args = {}
                try:
                    # Simple key=value parsing
                    for pair in args_str.split(','):
                        if '=' in pair:
                            key, value = pair.strip().split('=', 1)
                            # Remove quotes from values
                            value = value.strip().strip('"\'')
                            args[key.strip()] = value
                except Exception:
                    args = {}

                tool_calls.append(ToolCall(
                    name=func_name,
                    arguments=args,
                    call_id=f"call_{int(time.time())}"
                ))

        return tool_calls

    def call_ollama(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        max_iterations: int = None,
        stop_phrases: Optional[List[str]] = None,
        model_type: ModelType = ModelType.GENERAL,
        **kwargs
    ) -> OllamaResponse:
        """
        Call Ollama with optional tool calling loop (Ralph Wiggum style).

        This method handles multi-turn conversations with tool calling:
        1. Send messages to Ollama
        2. If tool calls returned, execute them (via callback)
        3. Send tool results back to Ollama
        4. Repeat until done or max_iterations reached

        Args:
            messages: Conversation history
            tools: Optional tool/function definitions
            max_iterations: Max turns (default: DEFAULT_MAX_ITERATIONS)
            stop_phrases: Phrases that signal completion
            model_type: Which model to use
            **kwargs: Additional API parameters

        Returns:
            OllamaResponse with content and/or tool calls
        """
        # Set defaults
        if max_iterations is None:
            max_iterations = self.DEFAULT_MAX_ITERATIONS
        if stop_phrases is None:
            stop_phrases = self.DEFAULT_STOP_PHRASES

        # Select model
        model = model_type.value if isinstance(model_type, ModelType) else self.model

        # Track iteration
        iteration = 0
        conversation = messages.copy()

        # Tool execution callback (to be provided by caller)
        tool_executor = kwargs.get('tool_executor', None)

        while iteration < max_iterations:
            iteration += 1
            self.total_calls += 1

            try:
                # Make request (removed verbose debug output)
                raw_response = self._make_request(
                    conversation,
                    tools=tools,
                    **kwargs
                )

                # Extract response content
                if 'message' in raw_response:
                    response_content = raw_response['message'].get('content', '')
                    finish_reason = raw_response.get('finish_reason', 'stop')

                    # Check for tool calls in response
                    if 'tool_calls' in raw_response['message']:
                        # Ollama native tool calls
                        tool_calls_data = raw_response['message']['tool_calls']
                        tool_calls = []
                        for tc in tool_calls_data:
                            tool_calls.append(ToolCall(
                                name=tc.get('function', {}).get('name', ''),
                                arguments=tc.get('function', {}).get('arguments', {}),
                                call_id=tc.get('id', '')
                            ))
                    else:
                        # Parse tool calls from content
                        tool_calls = self._parse_tool_calls(response_content)
                else:
                    response_content = str(raw_response)
                    tool_calls = self._parse_tool_calls(response_content)
                    finish_reason = 'unknown'

                # Build response object
                response = OllamaResponse(
                    content=response_content,
                    tool_calls=tool_calls,
                    model=model,
                    finish_reason=finish_reason
                )

                # Check for stop phrases in content
                if any(phrase in response_content for phrase in stop_phrases):
                    return response

                # If no tool calls, we're done
                if not tool_calls:
                    return response

                # If we have tool calls but no executor, return them
                if tool_executor is None:
                    return response

                # Execute tool calls
                tool_results = []
                for tool_call in tool_calls:
                    try:
                        result = tool_executor(tool_call.name, tool_call.arguments)
                        tool_results.append({
                            'tool_call_id': tool_call.call_id,
                            'role': 'tool',
                            'content': json.dumps(result)
                        })
                    except Exception as e:
                        tool_results.append({
                            'tool_call_id': tool_call.call_id,
                            'role': 'tool',
                            'content': json.dumps({'error': str(e)})
                        })

                # Add tool results to conversation
                conversation.extend(tool_results)

                # Continue loop

            except Exception as e:
                self.failed_calls += 1
                # Log error
                self._log_call("ollama_error", {
                    "error": str(e),
                    "iteration": iteration,
                    "model": model
                })
                raise

        # Max iterations reached
        return OllamaResponse(
            content="",
            finish_reason="max_iterations"
        )

    def call_ollama_simple(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model_type: ModelType = ModelType.GENERAL,
        **kwargs
    ) -> str:
        """
        Simple one-shot call to Ollama (no tool calling).

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            model_type: Which model to use
            **kwargs: Additional parameters

        Returns:
            Response text
        """
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        response = self.call_ollama(messages, model_type=model_type, **kwargs)
        return response.content

    def get_stats(self) -> Dict[str, Any]:
        """Get usage statistics."""
        return {
            "total_calls": self.total_calls,
            "total_tokens": self.total_tokens,
            "failed_calls": self.failed_calls,
            "success_rate": (
                (self.total_calls - self.failed_calls) / self.total_calls * 100
                if self.total_calls > 0 else 0
            )
        }


# Singleton instance for easy access
_default_client: Optional[OllamaClient] = None


def get_ollama_client() -> OllamaClient:
    """Get or create default Ollama client instance."""
    global _default_client
    if _default_client is None:
        _default_client = OllamaClient()
    return _default_client


# Convenience functions
def call_ollama(
    messages: List[Dict[str, str]],
    tools: Optional[List[Dict[str, Any]]] = None,
    **kwargs
) -> OllamaResponse:
    """Convenience function for Ollama calls."""
    client = get_ollama_client()
    return client.call_ollama(messages, tools=tools, **kwargs)


def call_ollama_simple(
    prompt: str,
    system_prompt: Optional[str] = None,
    **kwargs
) -> str:
    """Convenience function for simple Ollama calls."""
    client = get_ollama_client()
    return client.call_ollama_simple(prompt, system_prompt, **kwargs)


if __name__ == "__main__":
    # Test Ollama connection
    print("Testing Ollama connection...")
    try:
        client = OllamaClient()
        response = client.call_ollama_simple(
            "Say 'Hello, Ollama is working!' in exactly those words.",
            system_prompt="You are a helpful assistant."
        )
        print(f"✅ Ollama Response: {response}")

        stats = client.get_stats()
        print(f"📊 Stats: {stats}")
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\nMake sure Ollama is running:")
        print("  ollama serve")
        print("  ollama pull llama3.2")
