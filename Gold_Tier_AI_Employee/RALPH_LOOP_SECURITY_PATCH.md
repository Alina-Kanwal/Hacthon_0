# Ralph Loop Security Integration Patch

## File: ralph_loop.py

### CHANGE 1: Add rate limiter import (after line 32)

**ADD:**
```python
from rate_limiter import RateLimiter, get_rate_limiter
```

---

### CHANGE 2: Add rate limiter to RalphLoop.__init__ (after line 70)

**ADD after `self.task_failed = False`:**
```python
        # Initialize rate limiter
        self.rate_limiter = get_rate_limiter()

        # Security statistics
        self.security_blocks = 0
        self.rate_limit_blocks = 0
        self.content_blocks = 0
```

---

### CHANGE 3: Add security check method to RalphLoop class

**ADD as new method after `_tool_check_rate_limit`:**
```python
    def _check_security_before_tool(
        self,
        tool_name: str,
        tool_arguments: Dict[str, Any],
        task_id: str
    ) -> Tuple[bool, Optional[str]]:
        """
        Perform security checks before executing a tool.

        Args:
            tool_name: Name of tool to execute
            tool_arguments: Arguments for the tool
            task_id: Task identifier

        Returns:
            Tuple of (allowed: bool, block_reason: Optional[str])
        """
        # Rate limit checks
        if tool_name in ['send_email', 'create_draft_invoice', 'post_social']:
            # Map tool names to action types
            action_type_map = {
                'send_email': 'email_send',
                'create_draft_invoice': 'odoo_invoice',
                'post_social': 'social_post'
            }

            action_type = action_type_map.get(tool_name)
            if action_type:
                # Build details for rate limiter
                details = {}

                if tool_name == 'send_email':
                    details = {
                        'content': tool_arguments.get('body', ''),
                        'recipient': tool_arguments.get('to', '')
                    }
                elif tool_name == 'create_draft_invoice':
                    details = {
                        'amount': self._calculate_invoice_amount(tool_arguments.get('invoice_lines', [])),
                        'partner_id': tool_arguments.get('partner_id'),
                        'new_payee': tool_arguments.get('new_payee', False)
                    }
                elif tool_name == 'post_social':
                    details = {
                        'content': tool_arguments.get('message', ''),
                        'platform': tool_arguments.get('platform', '')
                    }

                # Check rate limit
                allowed, reason, block_type = self.rate_limiter.check_can_do(action_type, details)

                if not allowed:
                    self.security_blocks += 1

                    if block_type == 'rate_limit':
                        self.rate_limit_blocks += 1
                    elif block_type == 'forbidden_content':
                        self.content_blocks += 1

                    # Log security block
                    log_action(
                        "security_block",
                        {
                            "task_id": task_id,
                            "tool": tool_name,
                            "block_type": block_type,
                            "reason": reason
                        },
                        result="blocked"
                    )

                    return False, reason

        # Content safety checks for email and social posts
        if tool_name in ['send_email', 'post_social']:
            content = ""
            if tool_name == 'send_email':
                content = tool_arguments.get('body', '') + " " + tool_arguments.get('subject', '')
            elif tool_name == 'post_social':
                content = tool_arguments.get('message', '')

            if content:
                safe, safety_reason = self.rate_limiter.check_content_safety(
                    content,
                    tool_name
                )

                if not safe:
                    self.security_blocks += 1
                    self.content_blocks += 1

                    log_action(
                        "security_content_block",
                        {
                            "task_id": task_id,
                            "tool": tool_name,
                            "reason": safety_reason
                        },
                        result="blocked"
                    )

                    return False, safety_reason

        # All security checks passed
        return True, None

    def _calculate_invoice_amount(self, invoice_lines: List[Dict[str, Any]]) -> float:
        """Calculate total amount from invoice lines."""
        total = 0.0
        for line in invoice_lines:
            quantity = line.get('quantity', 0)
            price = line.get('price_unit', 0)
            total += float(quantity) * float(price)
        return total
```

---

### CHANGE 4: Update _execute_tool method (around line 210)

**REPLACE the existing _execute_tool method with:**
```python
    def _execute_tool(
        self,
        tool_name: str,
        tool_arguments: Dict[str, Any],
        task_id: str
    ) -> Dict[str, Any]:
        """
        Execute a tool call with security checks.

        Args:
            tool_name: Name of the tool to execute
            tool_arguments: Arguments for the tool
            task_id: Task identifier for logging

        Returns:
            Tool execution result
        """
        # Security check before execution
        allowed, block_reason = self._check_security_before_tool(
            tool_name,
            tool_arguments,
            task_id
        )

        if not allowed:
            # Security block - return error result
            # This will be fed back to Ollama so it can adapt
            return {
                "error": f"Security block: {block_reason}",
                "blocked": True,
                "block_reason": block_reason,
                "suggestion": "Consider alternative approach or request human approval"
            }

        # Security checks passed - proceed with tool execution
        if tool_name not in self.tool_executors:
            return {
                "error": f"Unknown tool: {tool_name}",
                "available_tools": list(self.tool_executors.keys())
            }

        executor = self.tool_executors[tool_name]
        result = executor(tool_arguments, task_id=task_id)

        # If tool succeeded, increment rate limit counter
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

### CHANGE 5: Add security statistics to run_ralph_loop return value

**MODIFY the final return in run_ralph_loop (around line 410):**

**ADD to the result dictionary:**
```python
        # Add security statistics to result
        result["security_stats"] = {
            "total_blocks": self.security_blocks,
            "rate_limit_blocks": self.rate_limit_blocks,
            "content_blocks": self.content_blocks
        }
```

---

## Summary of Changes

| Line | Change | Type |
|------|--------|------|
| 32 | Add rate limiter import | Import |
| 70 | Add rate limiter to __init__ | Init |
| New | Add _check_security_before_tool() | Method |
| New | Add _calculate_invoice_amount() | Method |
| 210 | Update _execute_tool() with security | Update |
| 410 | Add security stats to result | Update |

---

## Testing Security Features

### Test 1: Rate Limit Blocking
```bash
# Create task that will exceed rate limit
python -c "
from rate_limiter import RateLimiter

limiter = RateLimiter()

# Simulate 10 emails already sent
for i in range(10):
    limiter.increment('email_send')

# Try 11th
allowed, reason, _ = limiter.check_can_do('email_send')
print(f'Allowed: {allowed}')
print(f'Reason: {reason}')
"

# Expected: Allowed: False, Reason: Rate limit exceeded
```

### Test 2: Content Blocking
```bash
python -c "
from rate_limiter import RateLimiter

limiter = RateLimiter()

# Test forbidden content
content = 'Buy now!!! Click here for 100% FREE!!!'
safe, reason = limiter.check_content_safety(content, 'email_send')
print(f'Safe: {safe}')
print(f'Reason: {reason}')
"

# Expected: Safe: False, Reason: Potential spam
```

### Test 3: High-Value Payment Block
```bash
python -c "
from rate_limiter import RateLimiter

limiter = RateLimiter()

# Test high-value payment
allowed, reason, _ = limiter.check_can_do('payment_process', {
    'amount': 5000,
    'partner_id': 'customer_123'
})
print(f'Allowed: {allowed}')
print(f'Reason: {reason}')
"

# Expected: Allowed: False, Reason: High-value transaction ($5000 >= $100)
```

---

## Complete Security Flow

```
Tool Call Request
       ↓
Security Check #1: Rate Limit
       ↓
Security Check #2: High Value (if payment)
       ↓
Security Check #3: New Payee (if payment)
       ↓
Security Check #4: Content Safety (if email/social)
       ↓
All Checks Passed?
       ↓
    YES → Execute Tool → Increment Counter → Return Result
    NO → Block → Return Error to Ollama → Ollama Adapts
```

---

*Ralph Loop Security Integration - Version 1.0*
*Last Updated: 2026-03-05*
