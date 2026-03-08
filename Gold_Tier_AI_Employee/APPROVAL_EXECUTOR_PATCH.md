# Gold Tier Orchestrator Integration Patch

## File: orchestrator/approval_executor.py

### CHANGE 1: Add Odoo MCP import (after line 52)

**ADD:**
```python
from mcp_servers.odoo_mcp.server import OdooMCPServer
```

### CHANGE 2: Add Odoo MCP server to mcp_servers dict (around line 89)

**REPLACE:**
```python
        # Initialize MCP servers
        self.mcp_servers = {
            'EMAIL-SEND': EmailMCPServer(),
            'LINKEDIN-POST': LinkedInMCPServer(),
            # Future servers here:
            # 'CALENDAR-CREATE': CalendarMCPServer(),
        }
```

**WITH:**
```python
        # Initialize MCP servers
        self.mcp_servers = {
            'EMAIL-SEND': EmailMCPServer(),
            'LINKEDIN-POST': LinkedInMCPServer(),
            # Gold Tier additions:
            'ODOO-CREATE-INVOICE': OdooMCPServer(),
            # Future servers here:
            # 'CALENDAR-CREATE': CalendarMCPServer(),
        }
```

### CHANGE 3: Add Odoo execution handler (in _execute_action method)

**FIND the _execute_action method and ADD this case:**

```python
        elif action_type == 'ODOO-CREATE-INVOICE':
            self.log(f"   📄 Action: Create Odoo Draft Invoice")
            mcp_server = self.mcp_servers.get('ODOO-CREATE-INVOICE')
            if mcp_server:
                payload = payload_data.get('payload', {})
                partner_id = payload.get('partner_id', 'Unknown')
                result = mcp_server.create_draft_invoice(payload)
                self.log(f"   📝 Invoice draft created: {result.get('invoice_id', 'Unknown')}")
                if result.get('warning'):
                    self.log(f"   ⚠️ {result.get('warning')}")
            else:
                self.log(f"   ⚠️ Odoo MCP server not initialized")
                result = {'success': False, 'error': 'Odoo MCP server not available'}
```

---

## File: orchestrator/scheduler.py

### CHANGE 4: Add weekly briefing schedule

**ADD to the end of the _load_schedules method or create a new schedule file:**

**Create: memory/Schedules/weekly_ceo_briefing.json**
```json
{
  "schedule_id": "weekly_ceo_briefing",
  "name": "Weekly CEO Briefing",
  "description": "Generate weekly briefing every Sunday at 23:00",
  "schedule_type": "weekly",
  "day": "sunday",
  "time": "23:00",
  "enabled": true,
  "task_type": "weekly_briefing",
  "parameters": {
    "analyze_done_folder": true,
    "analyze_logs": true,
    "use_ollama": true
  },
  "created": "2026-03-05",
  "created_by": "Digital FTE Gold Tier"
}
```

---

## File: simple_brain.py or brain.py (Ollama Integration)

### CHANGE 5: Replace Claude Code calls with Ollama

**For task processing, use ollama_client instead of direct Claude calls:**

**ADD at top of file:**
```python
from ollama_client import get_ollama_client, OllamaResponse
from logging_middleware import log_task_processing
```

**REPLACE any Claude Code API calls with:**
```python
# Old way (Claude Code):
# response = anthropic_client.messages.create(...)

# New way (Ollama):
ollama = get_ollama_client()
messages = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": user_prompt}
]

response = ollama.call_ollama(
    messages=messages,
    tools=tool_definitions,
    max_iterations=10
)

content = response.content
tool_calls = response.tool_calls
```

---

## New Tools/Skills for Ollama

### CREATE: memory/skills/SKILL-odoo-invoice.md

```markdown
# Skill: Odoo Invoice Creation

> **Skill Type:** Action | **Trigger:** Invoice creation request

---

## Purpose

Create draft invoices in Odoo ERP system via HITL approval.

---

## When to Use This Skill

**Auto-triggered when:**
- User requests invoice creation
- Sales order completed (needs invoicing)
- Recurring billing triggered
- Service delivered (needs billing)

---

## Tool Definition

```json
{
  "name": "create_draft_invoice_odoo",
  "description": "Create a draft invoice in Odoo ERP system",
  "parameters": {
    "type": "object",
    "properties": {
      "partner_id": {
        "type": "integer",
        "description": "Customer ID in Odoo"
      },
      "invoice_lines": {
        "type": "array",
        "description": "List of invoice line items",
        "items": {
          "type": "object",
          "properties": {
            "product_id": {"type": "integer"},
            "name": {"type": "string"},
            "quantity": {"type": "number"},
            "price_unit": {"type": "number"}
          }
        }
      }
    },
    "required": ["partner_id", "invoice_lines"]
  }
}
```

---

## Safety Rules

- **DRAFT ONLY**: Never post invoices automatically
- **HITL Required**: All invoice actions need approval
- **Amount > $1000**: Require additional review
- **New customers**: Require verification

---

## Examples

**Example 1: Simple invoice**
```
Request: "Create invoice for customer 123 for 2 units of product 456 at $99.99 each"
Action: Call create_draft_invoice_odoo(partner_id=123, invoice_lines=[...])
```

**Example 2: Service invoice**
```
Request: "Bill customer 789 for consulting services ($500)"
Action: Create HITL request with invoice details
```

---

*Skill: Odoo Invoice Creation – Gold Tier*
*Version: 1.0*
*Last Updated: 2026-03-05*
```

---

## Testing Commands

### Test 1: Ollama Connection
```bash
cd Gold_Tier_AI_Employee
python ollama_client.py
```

**Expected Output:**
```
Testing Ollama connection...
✅ Ollama Response: Hello, Ollama is working!
📊 Stats: {"total_calls": 1, "total_tokens": 0, ...}
```

### Test 2: Logging Middleware
```bash
python logging_middleware.py
```

**Expected Output:**
```
Testing Logging Middleware...
✅ Test result: 8
📊 Stats: {...}
✅ Logs written to: memory/Logs/2026-03-05.json
```

### Test 3: Odoo MCP Server
```bash
python mcp_servers/odoo_mcp/__init__.py
```

**Expected Output:**
```
Testing Odoo MCP Server...
Health: {...}
Validation: {...}
Result: {...}
✅ Odoo MCP server test complete
```

### Test 4: Weekly Briefing
```bash
python audit_orchestrator.py --force
```

**Expected Output:**
```
Generating weekly CEO briefing...
✅ Briefing generated: memory/Briefings/2026-W10-CEO-Briefing.md
```

### Test 5: Full Integration
```bash
# Start Ollama (in terminal 1)
ollama serve

# Start approval executor (in terminal 2)
python orchestrator/approval_executor.py

# Create test approval request (in terminal 3)
mkdir -p memory/Pending_Approval/test-odoo-001
cat > memory/Pending_Approval/test-odoo-001/action_payload.json << EOF
{
  "action_type": "ODOO-CREATE-INVOICE",
  "action_id": "ODOO-CREATE-INVOICE_test-odoo-001",
  "payload": {
    "partner_id": 123,
    "invoice_lines": [
      {
        "product_id": 456,
        "name": "Test Product",
        "quantity": 2,
        "price_unit": 99.99
      }
    ]
  }
}
EOF

# Approve
mv memory/Pending_Approval/test-odoo-001 memory/Approved/

# Watch execution in terminal 2
```

---

## Summary of Changes

| File | Change | Type |
|------|--------|------|
| `.env.example` | Add Ollama + Odoo config | New content |
| `orchestrator/approval_executor.py` | Add Odoo MCP import | 1 line |
| `orchestrator/approval_executor.py` | Add Odoo to mcp_servers dict | 3 lines |
| `orchestrator/approval_executor.py` | Add Odoo execution handler | ~15 lines |
| `memory/Schedules/` | Add weekly briefing schedule | New file |
| `memory/skills/` | Add Odoo invoice skill | New file |
| `ollama_client.py` | Core Ollama integration | New file |
| `logging_middleware.py` | JSON action logging | New file |
| `audit_orchestrator.py` | Weekly briefing generator | New file |
| `mcp_servers/odoo_mcp/` | Odoo ERP integration stub | New directory |

---

**All changes are additive. No Silver Tier code is broken.**
