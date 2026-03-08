# Ralph Loop Approval Integration

## File: ralph_loop.py

### CHANGE 1: Add approval_handler import (after line 32)

**ADD:**
```python
from approval_handler import ApprovalHandler, get_approval_handler
```

---

### CHANGE 2: Add approval handler to RalphLoop.__init__ (after line 75)

**ADD after `self.content_blocks = 0`:**
```python
        # Initialize approval handler
        self.approval_handler = get_approval_handler()

        # Approval state
        self.waiting_for_approval = False
        self.current_approval_id = None
```

---

### CHANGE 3: Add approval trigger helper method to RalphLoop class

**ADD as new method after `_check_security_before_tool`:**
```python
    def _trigger_approval(
        self,
        task_id: str,
        task_file: str,
        tool_name: str,
        tool_arguments: Dict[str, Any],
        risk_level: str,
        reasoning: str
    ) -> Dict[str, Any]:
        """
        Trigger HITL approval for high-risk action.

        Args:
            task_id: Task identifier
            task_file: Original task file path
            tool_name: Tool requiring approval
            tool_arguments: Arguments for the tool
            risk_level: Risk level (low/medium/high)
            reasoning: Ollama's reasoning

        Returns:
            Result indicating approval waiting state
        """
        # Build task summary
        task_summary = f"Task {task_id}: {tool_name} action requires approval"

        # Build proposed action description
        proposed_action = f"Tool: {tool_name}\n"
        proposed_action += f"Arguments: {json.dumps(tool_arguments, indent=2)}"

        # Create approval request
        approval_id = self.approval_handler.create_approval_request(
            task_id=task_id,
            task_file=task_file,
            task_summary=task_summary,
            proposed_action=proposed_action,
            risk_level=risk_level,
            reasoning=reasoning,
            metadata={
                'tool_name': tool_name,
                'tool_arguments': tool_arguments,
                'action_payload': tool_arguments
            }
        )

        # Set approval waiting state
        self.waiting_for_approval = True
        self.current_approval_id = approval_id

        # Log approval trigger
        log_action(
            "approval_triggered",
            {
                "task_id": task_id,
                "approval_id": approval_id,
                "tool": tool_name,
                "risk_level": risk_level
            },
            result="waiting_approval"
        )

        # Return waiting result
        return {
            "waiting_approval": True,
            "approval_id": approval_id,
            "message": f"Approval required for {tool_name}. Request ID: {approval_id}",
            "risk_level": risk_level,
            "location": f"memory/Pending_Approval/{approval_id}/"
        }

    def _is_high_risk_action(
        self,
        tool_name: str,
        tool_arguments: Dict[str, Any]
    ) -> Tuple[bool, str, str]:
        """
        Check if an action requires approval.

        Args:
            tool_name: Name of tool
            tool_arguments: Tool arguments

        Returns:
            Tuple of (requires_approval: bool, risk_level: str, reasoning: str)
        """
        # High-value payments (>$100)
        if tool_name == 'create_draft_invoice':
            amount = self._calculate_invoice_amount(tool_arguments.get('invoice_lines', []))
            if amount >= 100:
                return True, "high", f"Payment amount ${amount:.2f} exceeds $100 threshold"

            # New payee check
            partner_id = tool_arguments.get('partner_id')
            if partner_id and not self._is_known_payee(partner_id):
                return True, "medium", f"New payee {partner_id} - first-time payment requires approval"

        # Social DMs and replies (high risk)
        if tool_name == 'post_social':
            post_type = tool_arguments.get('post_type', 'post')
            if post_type in ['dm', 'reply', 'comment']:
                return True, "high", f"Social media {post_type} requires human review"

        # Email to external recipients
        if tool_name == 'send_email':
            to = tool_arguments.get('to', '')
            if not self._is_internal_email(to):
                # Check for high-risk keywords
                subject = tool_arguments.get('subject', '')
                body = tool_arguments.get('body', '')
                content = subject + ' ' + body

                # Check for risky keywords
                risky_keywords = ['payment', 'invoice', 'contract', 'legal', 'urgent']
                if any(keyword.lower() in content.lower() for keyword in risky_keywords):
                    return True, "medium", f"External email with sensitive content: {keyword}"

        # File operations on critical paths
        if tool_name in ['file_delete', 'file_overwrite']:
            path = tool_arguments.get('path', '')
            critical_paths = ['memory/Vault', 'memory/Company_Handbook.md', 'memory/Business_Goals.md']
            if any(critical in path for critical in critical_paths):
                return True, "high", f"Attempt to modify/delete critical file: {path}"

        # Odoo post invoice (not just draft)
        if tool_name == 'post_odoo_invoice':
            return True, "high", "Posting invoice to Odoo (beyond draft) requires approval"

        return False, "low", "Normal operation"

    def _is_known_payee(self, partner_id: str) -> bool:
        """Check if payee is known (in rate limiter's known_payees list)."""
        known_payees = self.rate_limiter.known_payees
        return partner_id in known_payees

    def _is_internal_email(self, email: str) -> bool:
        """Check if email is internal."""
        # TODO: Configure internal domain in .env
        internal_domains = os.getenv('INTERNAL_EMAIL_DOMAINS', '').split(',')
        return any(domain in email for domain in internal_domains if domain)
```

---

### CHANGE 4: Update _execute_tool method to include approval check

**MODIFY the existing _execute_tool method (around line 210):**

**REPLACE the beginning of _execute_tool with:**
```python
    def _execute_tool(
        self,
        tool_name: str,
        tool_arguments: Dict[str, Any],
        task_id: str
    ) -> Dict[str, Any]:
        """
        Execute a tool call with security and approval checks.

        Args:
            tool_name: Name of the tool to execute
            tool_arguments: Arguments for the tool
            task_id: Task identifier for logging

        Returns:
            Tool execution result
        """
        # STEP 1: Security check (rate limits, content safety)
        allowed, block_reason = self._check_security_before_tool(
            tool_name,
            tool_arguments,
            task_id
        )

        if not allowed:
            # Security block - return error result
            return {
                "error": f"Security block: {block_reason}",
                "blocked": True,
                "block_reason": block_reason,
                "suggestion": "Consider alternative approach or request human approval"
            }

        # STEP 2: High-risk action approval check
        requires_approval, risk_level, reasoning = self._is_high_risk_action(
            tool_name,
            tool_arguments
        )

        if requires_approval:
            # Get task file for approval request
            task_file = self.current_task_file if hasattr(self, 'current_task_file') else "unknown"

            # Trigger approval workflow
            return self._trigger_approval(
                task_id=task_id,
                task_file=task_file,
                tool_name=tool_name,
                tool_arguments=tool_arguments,
                risk_level=risk_level,
                reasoning=reasoning
            )

        # STEP 3: All checks passed - proceed with tool execution
        if tool_name not in self.tool_executors:
            return {
                "error": f"Unknown tool: {tool_name}",
                "available_tools": list(self.tool_executors.keys())
            }

        executor = self.tool_executors[tool_name]
        result = executor(tool_arguments, task_id=task_id)

        # STEP 4: If tool succeeded, increment rate limit counter
        if result.get('success', False) and tool_name in ['send_email', 'create_draft_invoice', 'post_social']:
            action_type_map = {
                'send_email': 'email_send',
                'create_draft_invoice': 'odoo_invoice',
                'post_social': 'social_post'
            }

            action_type = action_type_map.get(tool_name)
            if action_type:
                self.rate_limiter.increment(action_type)

        return result
```

---

### CHANGE 5: Update run_ralph_loop to handle approval waiting

**MODIFY the main loop in run_ralph_loop (around line 350):**

**REPLACE the tool execution section with:**
```python
        # Execute tool calls if present
        if response.tool_calls:
            for tool_call in response.tool_calls:
                # Set current task file for approval requests
                self.current_task_file = initial_files[0] if initial_files else "unknown"

                result = self._execute_tool(
                    tool_call.name,
                    tool_call.arguments,
                    task_id=task_id
                )

                # Check if waiting for approval
                if result.get('waiting_approval'):
                    # Pause loop - waiting for human approval
                    self.log(f"⏸️  Waiting for approval: {result['approval_id']}")

                    # Add tool result to conversation
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.call_id,
                        "content": json.dumps(result)
                    })

                    # Return waiting state
                    return {
                        "status": "waiting_approval",
                        "approval_id": result['approval_id'],
                        "task_id": task_id,
                        "messages": messages,
                        "iteration": self.iteration,
                        "suggestion": "Move approval folder to /Approved/ to resume"
                    }

                # Add tool result to conversation
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.call_id,
                    "content": json.dumps(result)
                })

                # Check for completion signals
                if tool_call.name == 'task_complete':
                    self.task_complete = True
                    break
```

---

### CHANGE 6: Add resume method for post-approval continuation

**ADD as new method after run_ralph_loop:**
```python
    def resume_from_approval(
        self,
        approval_id: str,
        task_id: str,
        messages: List[Dict[str, Any]],
        iteration: int
    ) -> Dict[str, Any]:
        """
        Resume Ralph Loop after approval is granted.

        Args:
            approval_id: Approval request ID
            task_id: Task identifier
            messages: Conversation history
            iteration: Previous iteration count

        Returns:
            Final result after completion
        """
        self.log(f"▶️  Resuming task {task_id} after approval {approval_id}")

        # Restore state
        self.iteration = iteration
        self.waiting_for_approval = False
        self.current_approval_id = None

        # Add approval confirmation to conversation
        messages.append({
            "role": "system",
            "content": f"APPROVAL GRANTED: {approval_id}. You may now proceed with the previously requested action. Execute the tool call that was waiting for approval."
        })

        # Continue the loop
        return self._continue_loop(messages=messages, task_id=task_id)

    def _continue_loop(
        self,
        messages: List[Dict[str, Any]],
        task_id: str
    ) -> Dict[str, Any]:
        """
        Continue Ralph Loop from existing conversation.

        Args:
            messages: Conversation history
            task_id: Task identifier

        Returns:
            Final result
        """
        start_time = time.time()

        # Continue loop
        while self.iteration < self.max_iterations and not self.task_complete and not self.task_failed:
            self.iteration += 1

            # Call Ollama with tools
            response = self.ollama.call_ollama(
                messages=messages,
                tools=TOOL_DEFINITIONS,
                max_iterations=1
            )

            # Add assistant response
            messages.append({
                "role": "assistant",
                "content": response.content or "",
                "tool_calls": [tc.to_dict() for tc in response.tool_calls] if response.tool_calls else None
            })

            # Execute tool calls if present
            if response.tool_calls:
                for tool_call in response.tool_calls:
                    self.current_task_file = getattr(self, 'current_task_file', "unknown")

                    result = self._execute_tool(
                        tool_call.name,
                        tool_call.arguments,
                        task_id=task_id
                    )

                    # Check if another approval is needed (rare but possible)
                    if result.get('waiting_approval'):
                        return {
                            "status": "waiting_approval",
                            "approval_id": result['approval_id'],
                            "task_id": task_id,
                            "messages": messages,
                            "iteration": self.iteration
                        }

                    # Add tool result to conversation
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.call_id,
                        "content": json.dumps(result)
                    })

                    # Check for completion signals
                    if tool_call.name in ['task_complete', 'task_fail']:
                        if tool_call.name == 'task_complete':
                            self.task_complete = True
                        else:
                            self.task_failed = True
                        break

            # Check for completion phrases in response
            if response.content and any(phrase in response.content.lower() for phrase in
                  ["task_complete", "i'm done", "done processing", "task finished"]):
                self.task_complete = True
                break

            # Safety check for infinite loops
            if self.iteration >= self.max_iterations:
                self.log(f"⚠️  Max iterations ({self.max_iterations}) reached")
                self.task_failed = True
                break

        # Build final result
        elapsed_time = time.time() - start_time

        if self.task_complete:
            return {
                "status": "success",
                "task_id": task_id,
                "iterations": self.iteration,
                "elapsed_time": elapsed_time,
                "final_message": messages[-1].get('content', '') if messages else ''
            }
        else:
            return {
                "status": "failed",
                "task_id": task_id,
                "iterations": self.iteration,
                "elapsed_time": elapsed_time,
                "error": "Task did not complete successfully"
            }
```

---

## Summary of Changes

| Change | Location | Type | Purpose |
|--------|----------|------|---------|
| 1 | Line 32 | Import | Add approval_handler import |
| 2 | Line 75 | Init | Initialize approval handler and state |
| 3 | New | Method | Add `_trigger_approval()` helper |
| 3 | New | Method | Add `_is_high_risk_action()` checker |
| 3 | New | Method | Add `_is_known_payee()` helper |
| 3 | New | Method | Add `_is_internal_email()` helper |
| 4 | Line 210 | Update | Add approval check to `_execute_tool()` |
| 5 | Line 350 | Update | Handle waiting state in main loop |
| 6 | New | Method | Add `resume_from_approval()` for continuation |
| 6 | New | Method | Add `_continue_loop()` helper |

---

## High-Risk Action Triggers

| Tool | Trigger | Risk Level | Reasoning |
|------|---------|------------|-----------|
| `create_draft_invoice` | Amount >= $100 | High | Payment exceeds threshold |
| `create_draft_invoice` | New payee (unknown partner_id) | Medium | First-time payment |
| `post_social` | post_type = dm/reply/comment | High | Direct social interaction |
| `send_email` | External + sensitive keywords | Medium | External communication |
| `file_delete` | Critical paths (Vault, Handbook) | High | Deleting critical data |
| `file_overwrite` | Critical paths (Vault, Handbook) | High | Overwriting critical data |
| `post_odoo_invoice` | Always | High | Posting to production |

---

## Approval Flow Diagram

```
Tool Call Request
       ↓
Security Check (rate limit, content safety)
       ↓
PASS?
  YES → High-Risk Check?
  NO  → Block → Return Error
       ↓
   High-Risk?
    YES → Trigger Approval → Create /Pending_Approval/ folder
    NO  → Execute Tool → Return Result
             ↓
       Wait for Human
             ↓
    Human Decision?
       Approve → Resume Loop → Execute Tool
       Reject → Stop Task → Log Rejection
       Timeout → Auto-Reject → Stop Task
```

---

*Ralph Loop Approval Integration - Version 1.0*
*Last Updated: 2026-03-05*
