# Ralph Loop Quick Start

## Fast Setup (5 minutes)

### 1. Install Dependencies
```bash
pip install watchdog python-dotenv requests
```

### 2. Start Ollama
```bash
# Terminal 1
ollama serve
ollama pull llama3.2
```

### 3. Test Ralph Loop
```bash
# Terminal 2
python ralph_loop.py --task "Read Dashboard.md" --files memory/Dashboard.md
```

### 4. Start Main Orchestrator
```bash
# Terminal 3
python orchestrator/main_orchestrator.py
```

### 5. Create a Task
```bash
# Terminal 4
echo "# Test Task: Create a summary of the Dashboard" > memory/Needs_Action/test_summary.md
```

**Watch autonomous execution!** 🤖

---

## Available Tools

| Tool | Purpose | HITL Required |
|------|---------|---------------|
| `file_read` | Read file contents | No |
| `file_write` | Write/create files | No |
| `file_move` | Move files to folders | No |
| `file_list` | List directory contents | No |
| `send_email` | Send emails | **Yes** |
| `create_draft_invoice` | Create Odoo invoice | Draft only |
| `post_social` | Post to social media | **Yes** |
| `log_action` | Log events | No |
| `check_rate_limit` | Check rate limits | No |
| `task_complete` | Mark task done | No |
| `task_fail` | Mark task failed | No |

---

## Test Commands

### Quick Test
```bash
python ralph_loop.py \
  --task "Read Dashboard.md and summarize it" \
  --files memory/Dashboard.md
```

### Email Test (HITL)
```bash
python ralph_loop.py \
  --task "Send email to test@example.com saying hello" \
  --files memory/Needs_Action/test_email.md
```

### Complex Task Test
```bash
python ralph_loop.py \
  --task "Read Dashboard, create summary, and save to Business_Reports/" \
  --files memory/Dashboard.md
```

---

## Monitoring

### Watch Logs
```bash
# Today's log
tail -f memory/Logs/$(date +%Y-%m-%d).json

# All Ralph Loop actions
grep "ralph_" memory/Logs/$(date +%Y-%m-%d).json
```

### Check Status
```bash
# Tasks in Needs_Action
ls memory/Needs_Action/

# Completed tasks
ls memory/Done/

# Failed tasks
ls memory/Rejected/

# Pending approvals
ls memory/Pending_Approval/
```

---

## Common Tasks

### Create a Simple Task
```bash
echo "# Your task description here" > memory/Needs_Action/task_name.md
```

### Create an Email Task
```bash
cat > memory/Needs_Action/send_report.md << 'EOF'
# Send Weekly Report

Send email to ceo@example.com:
Subject: Weekly Report Ready
Body: Please check the Briefings folder for this week's report.
EOF
```

### Create an Invoice Task
```bash
cat > memory/Needs_Action/create_invoice.md << 'EOF'
# Create Invoice

Create a draft invoice in Odoo for customer 123:
- Product: Consulting Services
- Quantity: 10 hours
- Price: $150/hour
EOF
```

---

## Troubleshooting

### Ralph Loop not starting
```bash
# Check Ollama
curl http://localhost:11434/api/tags

# Check Python
python -c "from ralph_loop import RalphLoop; print('OK')"

# Check files
ls tool_definitions.py ralph_loop.py
```

### Tools not being called
```bash
# Verify tool definitions
python tool_definitions.py

# Test Ollama tool calling
curl http://localhost:11434/api/chat -d '{
  "model": "llama3.2",
  "messages": [{"role": "user", "content": "Use the file_read tool to read test.txt"}],
  "tools": [{"type": "function", "function": {"name": "file_read", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}}}}]
}'
```

### Tasks not processing
```bash
# Check main orchestrator running
ps aux | grep main_orchestrator

# Check Needs_Action folder
ls memory/Needs_Action/

# Check logs
tail -50 memory/Logs/$(date +%Y-%m-%d).json
```

---

## Configuration

### .env Settings
```bash
# Ralph Loop
MAX_ITERATIONS=15
MEMORY_DIR=memory
OLLAMA_MODEL=llama3.2

# Rate Limits
MAX_EMAILS_PER_DAY=10
MAX_SOCIAL_POSTS_PER_DAY=5
MAX_PAYMENTS_PER_HOUR=3

# Main Orchestrator
NEEDS_ACTION_PATH=memory/Needs_Action
POLL_INTERVAL=30
```

---

## File Locations

```
Gold_Tier_AI_Employee/
├── tool_definitions.py          # Tool schemas
├── ralph_loop.py                # Core loop
├── orchestrator/
│   └── main_orchestrator.py     # Task monitor
└── memory/
    ├── Needs_Action/            # Drop tasks here
    ├── Done/                    # Completed tasks
    ├── Rejected/                # Failed tasks
    ├── Pending_Approval/        # HITL approvals
    └── Logs/                    # JSONL logs
```

---

## Performance Tips

1. **Use llama3.2 for speed** (or llama3.2:1b for simple tasks)
2. **Keep tasks focused** (one objective per task)
3. **Provide clear instructions** (Ollama follows explicit directions)
4. **Break complex tasks** into subtasks if needed
5. **Monitor logs** to identify bottlenecks

---

## Safety Reminders

✅ **DO:**
- Start with simple tasks
- Monitor first few executions
- Review logs regularly
- Test HITL flow first
- Keep backups of memory/

❌ **DON'T:**
- Run production without testing
- Exceed rate limits
- Skip HITL approvals
- Ignore error logs
- Delete logs prematurely

---

## Getting Help

### Documentation
- `RALPH_LOOP_SUMMARY.md` - Complete overview
- `RALPH_LOOP_EDGE_CASES.md` - Test cases
- `MAIN_ORCHESTRATOR_INTEGRATION.md` - Integration guide

### Original Gold Docs
- `GOLD_TIER_SUMMARY.md` - Overall Gold Tier
- `ollama_client.py` - Ollama wrapper
- `logging_middleware.py` - Logging system

### Debug Mode
```bash
# Enable verbose logging
export LOG_LEVEL=DEBUG

# Run with debug output
python ralph_loop.py --task "..." --files "..." 2>&1 | tee debug.log
```

---

**Quick Start - Ralph Loop**
*Version: 1.0*
*Last Updated: 2026-03-05*
