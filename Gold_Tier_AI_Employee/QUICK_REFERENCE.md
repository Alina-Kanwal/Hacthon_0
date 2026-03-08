# Gold Tier Quick Reference

## Files Created (Ready to Use)

### Core Python Files ✅
```
✅ ollama_client.py          - Ollama API wrapper with tool calling
✅ logging_middleware.py     - JSON logging for all actions
✅ audit_orchestrator.py     - Weekly briefing generator
```

### MCP Server ✅
```
✅ mcp_servers/odoo_mcp/
   ├── __init__.py          - Odoo MCP server (stub)
   ├── config.py            - Odoo configuration
   └── server.py            - Main server module
```

### Configuration ✅
```
✅ .env.example              - Updated with Ollama + Odoo config
```

### Documentation ✅
```
✅ APPROVAL_EXECUTOR_PATCH.md    - Integration patches
✅ TESTING_EDGE_CASES.md         - 6 critical test cases
✅ GOLD_TIER_SUMMARY.md          - Complete implementation summary
✅ QUICK_REFERENCE.md            - This file
```

---

## Files to Update (Manual Steps)

### 1. orchestrator/approval_executor.py
**Add after line 52:**
```python
from mcp_servers.odoo_mcp.server import OdooMCPServer
```

**Update mcp_servers dict (around line 84):**
```python
self.mcp_servers = {
    'EMAIL-SEND': EmailMCPServer(),
    'LINKEDIN-POST': LinkedInMCPServer(),
    'ODOO-CREATE-INVOICE': OdooMCPServer(),  # NEW
}
```

**Add execution handler in _execute_action method:**
```python
elif action_type == 'ODOO-CREATE-INVOICE':
    # Execute Odoo invoice creation
    mcp_server = self.mcp_servers.get('ODOO-CREATE-INVOICE')
    if mcp_server:
        payload = payload_data.get('payload', {})
        result = mcp_server.create_draft_invoice(payload)
```

### 2. memory/Schedules/weekly_ceo_briefing.json
**Create new file:**
```json
{
  "schedule_id": "weekly_ceo_briefing",
  "name": "Weekly CEO Briefing",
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

### 3. memory/Business_Goals.md
**Create new file** (see GOLD_TIER_SUMMARY.md for full content)

### 4. memory/Dashboard.md
**Add Gold Tier section** (see APPROVAL_EXECUTOR_PATCH.md for exact content)

### 5. memory/Company_Handbook.md
**Append Gold Tier rules** (see APPROVAL_EXECUTOR_PATCH.md for exact content)

---

## Testing Commands

### Quick Test (5 minutes)
```bash
# 1. Test Ollama connection
python ollama_client.py

# 2. Test logging
python logging_middleware.py

# 3. Test Odoo MCP
python mcp_servers/odoo_mcp/__init__.py

# 4. Test briefing generation
python audit_orchestrator.py --force

# 5. Check results
ls memory/Briefings/
cat memory/Logs/*.json
```

### Full Test (30 minutes)
```bash
# Run all 6 edge cases
# See TESTING_EDGE_CASES.md for detailed instructions
```

---

## Environment Setup

### 1. Install Ollama
```bash
# Download from https://ollama.com
# Or:
curl -fsSL https://ollama.com/install.sh | sh

# Pull model
ollama pull llama3.2
```

### 2. Start Ollama
```bash
ollama serve
```

### 3. Configure .env
```bash
# Copy example
cp .env.example .env

# Edit settings
nano .env  # or use your preferred editor
```

### 4. Create directories
```bash
mkdir -p memory/Briefings
mkdir -p memory/Business_Reports
mkdir -p memory/Schedules
```

---

## Common Commands

### Start System
```bash
# Terminal 1: Start approval executor
python orchestrator/approval_executor.py

# Terminal 2: Start watchers
python watchers/run_watchers.py

# Terminal 3: Force briefing generation
python audit_orchestrator.py --force
```

### Check Status
```bash
# Check Ollama
curl http://localhost:11434/api/tags

# Check logs
cat memory/Logs/$(date +%Y-%m-%d).json

# Check briefings
ls memory/Briefings/

# Check approvals
ls memory/Pending_Approval/
ls memory/Approved/
```

### Debug
```bash
# Check Ollama logs
ollama logs

# Check Python errors
python ollama_client.py 2>&1 | tee debug.log

# Test specific component
python -c "from ollama_client import get_ollama_client; print(get_ollama_client().get_stats())"
```

---

## Troubleshooting

### Issue: Ollama not responding
```bash
# Check if running
ps aux | grep ollama

# Restart
pkill ollama
ollama serve

# Test connection
curl http://localhost:11434/api/generate -d '{"model":"llama3.2","prompt":"hi"}'
```

### Issue: Module not found
```bash
# Check Python path
python -c "import sys; print(sys.path)"

# Install from directory
pip install -e .

# Check imports
python -c "from ollama_client import get_ollama_client"
```

### Issue: Logs not being created
```bash
# Check directory exists
ls memory/Logs/

# Check permissions
ls -la memory/

# Test logging
python -c "from logging_middleware import log_action; log_action('test', {'test': 'data'})"
```

---

## File Locations

### Key Files
```
Gold_Tier_AI_Employee/
├── ollama_client.py              # Line 1-480
├── logging_middleware.py         # Line 1-520
├── audit_orchestrator.py         # Line 1-620
├── orchestrator/
│   └── approval_executor.py      # Line 52 (add import)
│                                # Line 84-89 (add Odoo)
├── memory/
│   ├── Briefings/                # Weekly briefings go here
│   ├── Business_Goals.md         # Create this
│   ├── Dashboard.md              # Update this
│   ├── Company_Handbook.md       # Update this
│   └── Schedules/
│       └── weekly_ceo_briefing.json  # Create this
└── mcp_servers/
    └── odoo_mcp/                 # New Odoo integration
        ├── __init__.py
        ├── config.py
        └── server.py
```

---

## Integration Checklist

- [ ] Copy Gold_Tier to Gold_Tier_AI_Employee
- [ ] Create 3 core Python files
- [ ] Create Odoo MCP server
- [ ] Update .env.example
- [ ] Update orchestrator/approval_executor.py
- [ ] Create memory/Schedules/weekly_ceo_briefing.json
- [ ] Create memory/Business_Goals.md
- [ ] Update memory/Dashboard.md
- [ ] Update memory/Company_Handbook.md
- [ ] Install Ollama
- [ ] Pull llama3.2 model
- [ ] Configure .env file
- [ ] Create memory/Briefings/ directory
- [ ] Create memory/Business_Reports/ directory
- [ ] Test Ollama connection
- [ ] Test logging
- [ ] Test Odoo MCP
- [ ] Test briefing generation
- [ ] Run all 6 edge case tests
- [ ] Verify Silver compatibility

---

## Next Steps

1. **Integration** (30 min)
   - Apply patches to orchestrator/
   - Create/update memory files
   - Configure .env

2. **Testing** (1 hour)
   - Run quick tests
   - Run edge case tests
   - Verify Silver compatibility

3. **Deployment** (15 min)
   - Stop Silver processes
   - Backup memory/
   - Start Gold processes

4. **Monitoring** (24 hours)
   - Watch logs
   - Check first weekly briefing
   - Verify all features working

---

## Support

### Documentation
- GOLD_TIER_SUMMARY.md - Complete overview
- TESTING_EDGE_CASES.md - Test cases
- APPROVAL_EXECUTOR_PATCH.md - Integration details

### Original Silver Docs
- silver-complete.md - Silver Tier features
- SILVER_*.md - All Silver documentation

### Getting Help
1. Check logs: `memory/Logs/YYYY-MM-DD.json`
2. Check Ollama: `ollama logs`
3. Check Python: `python -c "import ..."`
4. Review documentation files

---

*Quick Reference - Gold Tier*
*Version: 1.0*
*Last Updated: 2026-03-05*
