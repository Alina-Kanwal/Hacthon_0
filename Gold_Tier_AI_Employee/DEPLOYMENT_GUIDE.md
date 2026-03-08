# Gold Tier Deployment Guide – Production Ready

> **Digital FTE Gold Tier** – Ollama-Powered Autonomous Employee
> **Version:** 1.0 | **Last Updated:** 2026-03-05
> **Status:** Production Ready

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [System Requirements](#system-requirements)
3. [Odoo Community Installation](#odoo-community-installation)
4. [Installation](#installation)
5. [Configuration](#configuration)
6. [Starting the System](#starting-the-system)
7. [Scheduler Setup](#scheduler-setup)
8. [Monitoring](#monitoring)
9. [Backup & Recovery](#backup--recovery)
10. [Troubleshooting](#troubleshooting)
11. [Security Checklist](#security-checklist)

---

## Prerequisites

### Required Software

**1. Ollama (Local LLM)**
```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Verify installation
ollama --version
# Expected: ollama version is 0.1.x or higher

# Pull recommended model (llama3.2 for best tool calling)
ollama pull llama3.2
# Alternative: qwen2.5:7b, mistral:7b

# Start Ollama server
ollama serve

# Verify Ollama is running
curl http://localhost:11434/api/tags
# Expected: JSON response with models list
```

**2. Python 3.10+**
```bash
# Check Python version
python3 --version
# Expected: Python 3.10.x or higher

# Install pip if needed
sudo apt-get install python3-pip  # Debian/Ubuntu
brew install python3  # macOS
```

**3. Git (Optional, for backup)**
```bash
# Install git
sudo apt-get install git  # Debian/Ubuntu
brew install git  # macOS
```

### Recommended Models

| Model | Size | RAM | Tool Calling | Speed | Recommendation |
|-------|------|-----|--------------|-------|----------------|
| **llama3.2** | 4.7GB | 8GB | ✅ Excellent | Fast | **BEST CHOICE** |
| qwen2.5:7b | 4.7GB | 8GB | ✅ Good | Fast | Alternative |
| mistral:7b | 4.3GB | 8GB | ✅ Good | Fast | Alternative |
| llama3.1:8b | 4.7GB | 8GB | ✅ Excellent | Medium | More capable |
| llama3.1:70b | 40GB | 64GB | ✅ Excellent | Slow | Maximum capability |

**For production:** Use **llama3.2** (best balance of speed, capability, and tool calling)

**4. PostgreSQL Database (for Odoo)**
```bash
# Install PostgreSQL
sudo apt-get install postgresql postgresql-contrib  # Debian/Ubuntu
brew install postgresql  # macOS

# Start PostgreSQL service
sudo service postgresql start  # Debian/Ubuntu
brew services start postgresql  # macOS

# Create Odoo database user
sudo -u postgres createuser --createdb --pwprompt odoo
# Enter password when prompted (save for .env file)
```

---

## System Requirements

### Minimum Specifications

| Resource | Minimum | Recommended |
|----------|---------|-------------|
| **CPU** | 4 cores | 8+ cores |
| **RAM** | 8GB | 16GB+ |
| **Disk** | 10GB free | 50GB+ SSD |
| **OS** | Linux/macOS | Ubuntu 22.04 LTS / macOS 14+ |
| **Network** | Localhost | Localhost only |

### Network Ports

| Port | Service | External Access Required |
|------|---------|--------------------------|
| 11434 | Ollama API | ❌ NO (localhost only) |
| 25 | SMTP (email) | ✅ YES (outgoing) |
| 443 | MCP servers | ❌ NO (localhost only) |

**Security Note:** Ollama and MCP servers should **NEVER** be exposed to the internet. Run on localhost only.

---

## Odoo Community Installation

Odoo Community v19+ is required for the Gold Tier's accounting and invoicing features. Below are two installation methods: Docker (recommended) and manual installation.

### Method 1: Docker Installation (Recommended)

Docker is the easiest way to run Odoo Community locally.

**Prerequisites:**
```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Install Docker Compose
sudo apt-get install docker-compose  # Debian/Ubuntu
```

**Create docker-compose.yml:**
```yaml
version: '3.8'

services:
  db:
    image: postgres:15
    environment:
      POSTGRES_USER: odoo
      POSTGRES_PASSWORD: odoo_password
      POSTGRES_DB: postgres
    volumes:
      - db_data:/var/lib/postgresql/data
    restart: always

  odoo:
    image: odoo:19.0
    depends_on:
      - db
    ports:
      - "8069:8069"
    environment:
      HOST: db
      USER: odoo
      PASSWORD: odoo_password
    volumes:
      - odoo_data:/var/lib/odoo
      - ./odoo-addons:/mnt/extra-addons
    restart: always

volumes:
  db_data:
  odoo_data:
```

**Start Odoo:**
```bash
# Create directories
mkdir -p odoo-addons

# Start Odoo
docker-compose up -d

# Wait 30 seconds for Odoo to start
sleep 30

# Check logs
docker-compose logs -f odoo

# Access Odoo at http://localhost:8069
```

**Initialize Odoo:**
1. Open http://localhost:8069 in browser
2. Click "Manage Databases"
3. Create new database:
   - Database Name: `prod_db` (or your preferred name)
   - Email: `admin@yourcompany.com`
   - Password: `admin` (change immediately after login)
   - Language: English
   - Country: Your country
4. Click "Create database"
5. Wait for initialization (2-5 minutes)
6. Login with admin credentials

**Stop Odoo:**
```bash
docker-compose down
```

### Method 2: Manual Installation (Advanced)

For production or custom setups, install Odoo manually.

**Step 1: Install System Dependencies**
```bash
sudo apt-get update
sudo apt-get install -y \
    python3-pip python3-dev python3-venv \
    postgresql postgresql-client \
    libpq-dev libxml2-dev libxslt1-dev \
    libldap2-dev libsasl2-dev \
    build-essential wget git
```

**Step 2: Create Odoo User**
```bash
sudo useradd -m -s /bin/bash odoo
sudo passwd odoo
```

**Step 3: Clone Odoo Repository**
```bash
# Switch to odoo user
sudo su - odoo

# Clone Odoo 19.0
git clone --depth 1 --branch 19.0 https://github.com/odoo/odoo.git /home/odoo/odoo
cd /home/odoo/odoo

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt
pip install psycopg2-binary ldap3
```

**Step 4: Configure Odoo**
```bash
# Create config file
nano /home/odoo/odoo.conf
```

**odoo.conf content:**
```ini
[options]
admin_passwd = admin
db_host = localhost
db_port = 5432
db_user = odoo
db_password = odoo_password
dbfilter = ^prod_db$
addons_path = /home/odoo/odoo/addons
http_port = 8069
logfile = /home/odoo/odoo.log
log_level = info
```

**Step 5: Create Systemd Service**
```bash
# Exit odoo user
exit

# Create service file
sudo nano /etc/systemd/system/odoo.service
```

**odoo.service content:**
```ini
[Unit]
Description=Odoo 19.0
Requires=postgresql.service
After=network.target postgresql.service

[Service]
Type=simple
SyslogIdentifier=odoo
PermissionsStartOnly=true
User=odoo
Group=odoo
WorkingDirectory=/home/odoo/odoo
ExecStart=/home/odoo/odoo/venv/bin/python3 /home/odoo/odoo/odoo-bin -c /home/odoo/odoo.conf
Restart=always

[Install]
WantedBy=multi-user.target
```

**Start Odoo Service:**
```bash
# Enable service
sudo systemctl enable odoo

# Start service
sudo systemctl start odoo

# Check status
sudo systemctl status odoo

# View logs
sudo journalctl -u odoo -f
```

### Configure Odoo for Gold Tier

After Odoo is installed and running:

**1. Install Required Apps:**
```bash
# Login to Odoo (http://localhost:8069)
# Go to Apps menu
# Install these apps:
# - Accounting (account)
# - Invoicing (sale_management)
# - Customers (base)
# - Products (product)
```

**2. Create Test Data:**
```bash
# Create a test customer
# Go to Sales > Customers > Create
# Name: "Test Customer"
# Email: "test@example.com"
# Save

# Create a test product
# Go to Products > Products > Create
# Name: "Test Product"
# Sales Price: 99.99
# Save
```

**3. Note IDs for Configuration:**
```bash
# Check customer ID (e.g., 1, 2, 3...)
# Check product ID (e.g., 1, 2, 3...)
# Use these IDs in your .env file and test calls
```

### Verify Odoo Installation

```bash
# Test Odoo JSON-RPC connection
python3 odoo_mcp.py --health

# Expected output:
# {
#   "status": "healthy",
#   "mode": "production",
#   "message": "Connected to Odoo server",
#   "odoo_url": "http://localhost:8069",
#   "odoo_db": "prod_db",
#   "authenticated": true,
#   "uid": 2
# }

# Test invoice creation
python3 odoo_mcp.py --test-invoice --partner-id 1

# Test account summary
python3 odoo_mcp.py --test-summary
```

### Troubleshooting Odoo

**Issue: Odoo won't start**
```bash
# Check PostgreSQL is running
sudo service postgresql status

# Check Odoo logs
docker-compose logs odoo  # Docker
sudo journalctl -u odoo -f  # Manual

# Verify port 8069 is free
sudo lsof -i :8069
```

**Issue: Database connection failed**
```bash
# Verify PostgreSQL user
sudo -u postgres psql
\du  # List users
\q

# Test connection
psql -h localhost -U odoo -d postgres
```

**Issue: "Authentication failed"**
```bash
# Verify credentials in .env
cat .env | grep ODOO

# Test with wrong password to verify
python3 -c "
from odoo_mcp import OdooMCPServer
server = OdooMCPServer()
print(server.health_check())
"
```

---

## Installation

### Step 1: Clone or Copy Repository

```bash
# If using git
git clone <repository-url> Gold_Tier_AI_Employee
cd Gold_Tier_AI_Employee

# If copying folder
cp -r /path/to/Gold_Tier_AI_Employee ~/Gold_Tier_AI_Employee
cd ~/Gold_Tier_AI_Employee
```

### Step 2: Create Python Virtual Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate  # Windows

# Upgrade pip
pip install --upgrade pip
```

### Step 3: Install Dependencies

```bash
# Install all required packages
pip install -r requirements.txt

# If requirements.txt doesn't exist, install manually:
pip install python-dotenv requests pydantic
pip install ollama  # For Python Ollama client (optional)
```

### Step 4: Create .env File

```bash
# Create .env from template
cp .env.example .env

# Edit .env with your configuration
nano .env
```

**Example .env file:**
```bash
# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2

# Memory Directory
MEMORY_DIR=memory

# Rate Limiting
MAX_EMAILS_PER_DAY=10
MAX_PAYMENTS_PER_HOUR=3
MAX_SOCIAL_POSTS_PER_DAY=5

# Approval Timeout
APPROVAL_TIMEOUT_HOURS=24

# Internal Email Domains (no approval required)
INTERNAL_EMAIL_DOMAINS=company.com,internal.com

# Email Configuration (SMTP)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password

# LinkedIn Configuration (stub)
LINKEDIN_ACCESS_TOKEN=stub_token
LINKEDIN_PROFILE_ID=stub_profile

# Odoo Configuration
ODOO_URL=http://localhost:8069
ODOO_DB_NAME=database
ODOO_USERNAME=user
ODOO_PASSWORD=password

# Orchestrator Intervals
TASK_CHECK_INTERVAL=10
APPROVAL_CHECK_INTERVAL=30
DASHBOARD_UPDATE_INTERVAL=60

# Watchdog Configuration
WATCHDOG_CHECK_INTERVAL=300
```

### Step 5: Create Folder Structure

```bash
# Create all required directories
mkdir -p memory/{Inbox,Needs_Action,Pending_Approval,Approved,Rejected,Done,Briefings,Logs,Vault/Logs,Business_Reports,Templates,.orchestrator_state}

# Verify structure
tree memory -L 2
```

**Expected folder structure:**
```
memory/
├── Inbox/                    # Incoming tasks (from watcher)
├── Needs_Action/             # Tasks requiring human input
├── Pending_Approval/         # HITL approval requests
├── Approved/                 # Approved requests (temporary)
├── Rejected/                 # Rejected requests (archived)
├── Done/                     # Completed tasks
├── Briefings/                # CEO weekly briefings
├── Logs/                     # Daily JSONL logs
├── Vault/                    # Immutable archives
│   └── Logs/                 # Audit trail
├── Business_Reports/         # Generated reports
├── Templates/                # Document templates
└── .orchestrator_state/      # Active task state
```

### Step 6: Set File Permissions

```bash
# Make scripts executable
chmod +x *.py orchestrator/*.py

# Set memory directory permissions
chmod -R 755 memory/

# Set .env permissions (protect sensitive data)
chmod 600 .env
```

---

## Configuration

### Update Company Handbook

Edit `memory/Company_Handbook.md` with your company details:

```bash
nano memory/Company_Handbook.md
```

**Key sections to update:**
- Company name and mission
- Core values
- Business goals (revenue targets)
- Blacklist keywords (services to avoid)
- Internal email domains

### Update Business Goals

Edit `memory/Business_Goals.md` with your specific targets:

```bash
nano memory/Business_Goals.md
```

**Example:**
```markdown
# Business Goals – Digital FTE Corp

## Revenue Objectives

**Monthly Revenue Target:** $50,000
**Current Monthly Revenue:** $12,500
**Growth Target:** +20% month-over-month

## Blacklist Keywords

Dating services, gambling platforms, crypto exchanges, multi-level marketing, pyramid schemes

## Known Payees

customer_123, partner_456, supplier_789
```

---

## Twitter/X API Setup

Twitter (X) integration uses Twitter API v2 for posting tweets and fetching analytics.

### Step 1: Create Twitter Developer Account

1. Go to [Twitter Developer Portal](https://developer.twitter.com/en/portal/dashboard)
2. Sign in with your Twitter account
3. Apply for a developer account (requires approval)
4. Select "Bot" or "Professional" use case

### Step 2: Create a Twitter App

1. In the Developer Portal, click **Create Project**
2. Choose project name and description
3. Create a new **App** within the project
4. Note your **API Key** and **API Secret Key**

### Step 3: Generate Access Tokens

1. Go to your App's **Keys and Tokens** tab
2. Generate a **Bearer Token** (for OAuth 2.0)
3. Generate **Access Token** and **Access Token Secret** (for OAuth 1.0a - needed for media uploads)

### Step 4: Configure App Permissions

Your app needs these permissions:
- **Tweet.read** - Read tweets and timelines
- **Tweet.write** - Post tweets
- **Users.read** - Read user information
- **Media.upload** - Upload images (requires OAuth 1.0a)

### Step 5: Add Credentials to .env

Edit your `.env` file with Twitter credentials:

```bash
# Twitter/X API Credentials
TWITTER_BEARER_TOKEN=your_bearer_token_here
TWITTER_API_KEY=your_api_key_here
TWITTER_API_SECRET=your_api_secret_here
TWITTER_ACCESS_TOKEN=your_access_token_here
TWITTER_ACCESS_TOKEN_SECRET=your_access_token_secret_here

# Twitter Settings
TWITTER_STUB_MODE=false
TWITTER_DAILY_POST_LIMIT=5
TWITTER_AI_DISCLOSURE="\n\nSent via AI assistant"
```

### Step 6: Verify Installation

```bash
# Test Twitter connection
python twitter_mcp.py --health

# Expected output:
# {
#   "status": "healthy",
#   "mode": "production",
#   "message": "Connected to Twitter API v2",
#   "user_id": "123456789",
#   "authenticated": true,
#   "api_version": "v2"
# }

# Test tweet creation (dry run)
python twitter_mcp.py --test-post --message "Test tweet from AI"

# Get engagement summary
python twitter_mcp.py --test-summary --days 7
```

### Twitter Rate Limits

| Endpoint | Limit | Period |
|----------|-------|--------|
| Post tweets | 5/day | Configurable |
| Get user tweets | 15/15min | Twitter API v2 |
| Get tweet metrics | 75/15min | Twitter API v2 |

**Note:** Twitter API has its own rate limits. The `TWITTER_DAILY_POST_LIMIT` is an additional safety limit.

### Troubleshooting Twitter Integration

**Issue: "401 Unauthorized"**
```bash
# Verify bearer token
echo $TWITTER_BEARER_TOKEN

# Regenerate tokens in Developer Portal
# Update .env file
```

**Issue: "429 Too Many Requests"**
```bash
# Wait 15 minutes for rate limit reset
# Check current usage:
python -c "
from rate_limiter import get_rate_limiter
limiter = get_rate_limiter()
stats = limiter.get_stats()
import json
print(json.dumps(stats['limits']['social_post_tw'], indent=2))
"
```

**Issue: Media upload fails**
```bash
# OAuth 1.0a credentials required for media upload
# Ensure these are set in .env:
# TWITTER_API_KEY
# TWITTER_API_SECRET
# TWITTER_ACCESS_TOKEN
# TWITTER_ACCESS_TOKEN_SECRET

# Install OAuth library:
pip install requests-oauthlib
```

---

## Starting the System

### Development Mode (Manual Start)

**Terminal 1: Ollama Server**
```bash
# Activate virtual environment
source venv/bin/activate

# Start Ollama
ollama serve

# Keep this terminal open
# Ollama will log to console
```

**Terminal 2: Main Orchestrator**
```bash
# Activate virtual environment
source venv/bin/activate

# Start main orchestrator
python orchestrator/main_orchestrator.py

# Keep this terminal open
# Orchestrator will log to console
```

**Terminal 3: (Optional) Watchdog**
```bash
# Activate virtual environment
source venv/bin/activate

# Start watchdog
python watchdog_gold.py --interval 300

# Keep this terminal open
# Watchdog will log every 5 minutes
```

**Terminal 4: (Optional) Approval Handler**
```bash
# Activate virtual environment
source venv/bin/activate

# Start approval handler watcher
python approval_handler.py --watch

# Keep this terminal open
# Approval handler will log decisions
```

### Production Mode (Background Services)

**Using nohup (simplest):**
```bash
# Start Ollama in background
nohup ollama serve > ollama.log 2>&1 &

# Start orchestrator in background
nohup python orchestrator/main_orchestrator.py > orchestrator.log 2>&1 &

# Start watchdog in background
nohup python watchdog_gold.py > watchdog.log 2>&1 &

# Check processes
ps aux | grep -E "ollama|orchestrator|watchdog"
```

**Using screen (recommended for interactive monitoring):**
```bash
# Create screen for Ollama
screen -S ollama -dm ollama serve

# Create screen for orchestrator
screen -S orchestrator -dm python orchestrator/main_orchestrator.py

# Create screen for watchdog
screen -S watchdog -dm python watchdog_gold.py

# List screens
screen -ls

# Attach to screen (for monitoring)
screen -r orchestrator

# Detach from screen
# Press Ctrl+A, then D
```

**Using systemd (Linux production):**

See `systemd/digital-fte.service` in scheduler configuration below.

### Verify System is Running

```bash
# Check Ollama
curl http://localhost:11434/api/tags

# Check orchestrator logs
tail -f orchestrator.log

# Check dashboard
cat memory/Dashboard.md

# Check for active tasks
ls memory/Needs_Action/
ls memory/Pending_Approval/
```

---

## Scheduler Setup

### Option 1: Cron (Linux/macOS)

**Edit crontab:**
```bash
crontab -e
```

**Add these lines:**
```cron
# Gold Tier Digital FTE - Scheduled Tasks

# Main Orchestrator - Run continuously (restart if crashed)
# Run every minute to check if orchestrator is running
* * * * * cd ~/Gold_Tier_AI_Employee && source venv/bin/activate && python orchestrator/main_orchestrator.py --once >> orchestrator_cron.log 2>&1

# Watchdog - Every 5 minutes
*/5 * * * * cd ~/Gold_Tier_AI_Employee && source venv/bin/activate && python watchdog_gold.py --once >> watchdog_cron.log 2>&1

# Audit Orchestrator (Weekly Briefing) - Every Sunday 23:00
0 23 * * 0 cd ~/Gold_Tier_AI_Employee && source venv/bin/activate && python audit_orchestrator.py >> audit_cron.log 2>&1

# Rate Limiter Reset - Daily 00:00
0 0 * * * cd ~/Gold_Tier_AI_Employee && rm -f memory/Logs/daily_counts.json && echo "Rate limits reset at $(date)" >> rate_reset.log 2>&1

# Dashboard Update - Every hour
0 * * * * cd ~/Gold_Tier_AI_Employee && source venv/bin/activate && python update_dashboard.py --once >> dashboard_cron.log 2>&1

# Backup Vault to External Location - Daily 02:00
0 2 * * * rsync -av ~/Gold_Tier_AI_Employee/memory/Vault/ /path/to/backup/vault/ >> backup.log 2>&1
```

**Verify cron jobs:**
```bash
# List cron jobs
crontab -l

# Check cron logs
tail -f orchestrator_cron.log
tail -f watchdog_cron.log
```

### Option 2: systemd (Linux Production)

**Create service file:**
```bash
sudo nano /etc/systemd/system/digital-fte.service
```

**Service configuration:**
```ini
[Unit]
Description=Digital FTE Gold Tier - Autonomous AI Employee
After=network.target ollama.service

[Service]
Type=simple
User=your-username
WorkingDirectory=/home/your-username/Gold_Tier_AI_Employee
Environment="PATH=/home/your-username/Gold_Tier_AI_Employee/venv/bin"
ExecStart=/home/your-username/Gold_Tier_AI_Employee/venv/bin/python orchestrator/main_orchestrator.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

**Create Ollama service:**
```bash
sudo nano /etc/systemd/system/ollama.service
```

```ini
[Unit]
Description=Ollama Local LLM Server
After=network.target

[Service]
Type=simple
User=your-username
ExecStart=/usr/local/bin/ollama serve
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

**Enable and start services:**
```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable services (start on boot)
sudo systemctl enable digital-fte.service
sudo systemctl enable ollama.service

# Start services now
sudo systemctl start digital-fte.service
sudo systemctl start ollama.service

# Check status
sudo systemctl status digital-fte.service
sudo systemctl status ollama.service

# View logs
sudo journalctl -u digital-fte.service -f
sudo journalctl -u ollama.service -f
```

### Option 3: launchd (macOS Production)

**Create plist file:**
```bash
nano ~/Library/LaunchAgents/com.digitalft.orchestrator.plist
```

**Property list configuration:**
```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.digitalft.orchestrator</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Users/your-username/Gold_Tier_AI_Employee/venv/bin/python</string>
        <string>/Users/your-username/Gold_Tier_AI_Employee/orchestrator/main_orchestrator.py</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Users/your-username/Gold_Tier_AI_Employee</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/Users/your-username/Gold_Tier_AI_Employee/orchestrator.log</string>
    <key>StandardErrorPath</key>
    <string>/Users/your-username/Gold_Tier_AI_Employee/orchestrator_error.log</string>
</dict>
</plist>
```

**Load service:**
```bash
# Load service
launchctl load ~/Library/LaunchAgents/com.digitalft.orchestrator.plist

# Start service
launchctl start com.digitalft.orchestrator

# Check status
launchctl list | grep digitalft
```

---

## Monitoring

### Real-Time Monitoring

**1. Dashboard (always up-to-date)**
```bash
# View dashboard
cat memory/Dashboard.md

# Auto-refresh dashboard
watch -n 10 'cat memory/Dashboard.md'
```

**2. Live Logs**
```bash
# Today's action log
tail -f memory/Logs/$(date +%Y-%m-%d).json | jq .

# Watch for security blocks
tail -f memory/Logs/$(date +%Y-%m-%d).json | jq 'select(.action_type | contains("security"))'

# Watch for approvals
tail -f memory/Logs/$(date +%Y-%m-%d).json | jq 'select(.action_type | contains("approval"))'

# Watch for errors
tail -f memory/Logs/$(date +%Y-%m-%d).json | jq 'select(.result == "failure")'
```

**3. Process Monitoring**
```bash
# Check all processes
ps aux | grep -E "ollama|orchestrator|watchdog|ralph"

# Check Ollama health
curl http://localhost:11434/api/tags | jq .

# Check memory usage
free -h  # Linux
vm_stat  # macOS
```

### Monitoring Scripts

**Create monitor script:**
```bash
cat > scripts/monitor.sh << 'EOF'
#!/bin/bash

echo "=== Digital FTE Gold Tier Status ==="
echo ""
echo "1. Ollama Status:"
curl -s http://localhost:11434/api/tags | jq '.models[].name' || echo "❌ Ollama not responding"
echo ""

echo "2. Active Processes:"
ps aux | grep -E "orchestrator|watchdog" | grep -v grep || echo "❌ No processes running"
echo ""

echo "3. Pending Tasks:"
echo "   Needs_Action: $(ls memory/Needs_Action/ | wc -l)"
echo "   Pending_Approval: $(ls memory/Pending_Approval/ | wc -l)"
echo ""

echo "4. Today's Stats:"
TODAY=$(date +%Y-%m-%d)
if [ -f "memory/Logs/$TODAY.json" ]; then
    echo "   Total Actions: $(cat memory/Logs/$TODAY.json | jq 'length')"
    echo "   Successful: $(cat memory/Logs/$TODAY.json | jq '[.[] | select(.result == "success")] | length')"
    echo "   Failed: $(cat memory/Logs/$TODAY.json | jq '[.[] | select(.result == "failure")] | length')"
    echo "   Blocked: $(cat memory/Logs/$TODAY.json | jq '[.[] | select(.result == "blocked")] | length')"
else
    echo "   No logs yet today"
fi
echo ""

echo "5. Rate Limit Usage:"
if [ -f "memory/Logs/daily_counts.json" ]; then
    cat memory/Logs/daily_counts.json | jq .
else
    echo "   No rate limit data"
fi
echo ""

echo "6. Last Update:"
stat -f "%Sm" -t "%Y-%m-%d %H:%M:%S" memory/Dashboard.md 2>/dev/null || stat -c "%y" memory/Dashboard.md 2>/dev/null | cut -d'.' -f1
echo ""

echo "=== End Status ==="
EOF

chmod +x scripts/monitor.sh
```

**Run monitor:**
```bash
./scripts/monitor.sh
```

### Alerts (Optional)

**Email alert on critical failure:**
```bash
# Add to crontab
*/15 * * * * ~/Gold_Tier_AI_Employee/scripts/health_check.sh
```

**Create health_check.sh:**
```bash
cat > scripts/health_check.sh << 'EOF'
#!/bin/bash

# Check Ollama
if ! curl -s http://localhost:11434/api/tags > /dev/null; then
    echo "CRITICAL: Ollama is down" | mail -s "Digital FTE Alert" admin@company.com
fi

# Check orchestrator
if ! ps aux | grep -q "main_orchestrator.py"; then
    echo "CRITICAL: Orchestrator is down" | mail -s "Digital FTE Alert" admin@company.com
fi
EOF

chmod +x scripts/health_check.sh
```

---

## Backup & Recovery

### Backup Strategy

**1. Daily Vault Backup (via cron)**
```bash
# Add to crontab
0 2 * * * rsync -av ~/Gold_Tier_AI_Employee/memory/Vault/ /mnt/backup/vault/$(date +\%Y\%m\%d)/
```

**2. Weekly Full Backup**
```bash
# Create backup script
cat > scripts/backup.sh << 'EOF'
#!/bin/bash

BACKUP_DIR="/mnt/backup/gold_tier/$(date +%Y%m%d)"
SOURCE_DIR="$HOME/Gold_Tier_AI_Employee"

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Backup critical files
rsync -av \
    --exclude='venv/' \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    --exclude='.git/' \
    "$SOURCE_DIR/" "$BACKUP_DIR/"

# Compress
tar -czf "$BACKUP_DIR.tar.gz" "$BACKUP_DIR"

# Keep last 30 days
find /mnt/backup/gold_tier/ -type d -mtime +30 -exec rm -rf {} \;

echo "Backup completed: $BACKUP_DIR"
EOF

chmod +x scripts/backup.sh
```

**3. Git Backup (Optional)**
```bash
# Initialize git repo
cd ~/Gold_Tier_AI_Employee
git init
git add .
git commit -m "Initial commit"

# Create backup script
cat > scripts/git_backup.sh << 'EOF'
#!/bin/bash

cd ~/Gold_Tier_AI_Employee

# Add all changes
git add -A

# Commit with timestamp
git commit -m "Backup $(date +%Y-%m-%d_%H%M%S)"

# Push to remote (if configured)
git push origin main
EOF

chmod +x scripts/git_backup.sh
```

### Recovery Procedure

**Restore from backup:**
```bash
# Stop services
sudo systemctl stop digital-fte.service
sudo systemctl stop ollama.service

# Restore from backup
rsync -av /mnt/backup/gold_tier/20260305/ ~/Gold_Tier_AI_Employee/

# Restart services
sudo systemctl start ollama.service
sudo systemctl start digital-fte.service
```

**Disaster Recovery:**
```bash
# On new machine, clone repository
git clone <backup-repo> Gold_Tier_AI_Employee
cd Gold_Tier_AI_Employee

# Install dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Restore memory from backup
rsync -av /mnt/backup/memory/ ~/Gold_Tier_AI_Employee/memory/

# Start system
sudo systemctl start ollama.service
sudo systemctl start digital-fte.service
```

---

## Troubleshooting

### Common Issues

**Issue 1: Ollama not responding**
```bash
# Check if Ollama is running
ps aux | grep ollama

# Restart Ollama
pkill -9 ollama
ollama serve

# Check port availability
netstat -tlnp | grep 11434
```

**Issue 2: Orchestrator crashes**
```bash
# Check error logs
tail -50 orchestrator_error.log

# Check Python dependencies
source venv/bin/activate
pip list | grep -E "dotenv|requests|pydantic"

# Reinstall dependencies
pip install --upgrade -r requirements.txt
```

**Issue 3: Tasks stuck in Needs_Action**
```bash
# Check orchestrator is running
ps aux | grep main_orchestrator

# Check orchestrator logs
tail -50 orchestrator.log

# Manually trigger cycle
source venv/bin/activate
python orchestrator/main_orchestrator.py --once
```

**Issue 4: Approvals not processing**
```bash
# Check approval handler is running
ps aux | grep approval_handler

# Check Pending_Approval folder
ls memory/Pending_Approval/

# Manually check approvals
source venv/bin/activate
python approval_handler.py --once
```

**Issue 5: Rate limits not working**
```bash
# Check daily_counts.json exists
ls memory/Logs/daily_counts.json

# Reset rate limits
rm memory/Logs/daily_counts.json

# Check rate limiter configuration
cat .env | grep MAX_
```

**Issue 6: Dashboard not updating**
```bash
# Manually update dashboard
source venv/bin/activate
python update_dashboard.py --once

# Check dashboard file permissions
ls -l memory/Dashboard.md

# Verify analytics.json exists
ls memory/analytics.json
```

### Debug Mode

**Enable verbose logging:**
```bash
# Set environment variable
export LOG_LEVEL=DEBUG

# Run with verbose output
python orchestrator/main_orchestrator.py --verbose
```

**Check system health:**
```bash
# Run validation script
python validate_gold.py --full
```

---

## Security Checklist

### Pre-Deployment Security Checks

- [ ] **No API keys in code** - All credentials in `.env` file only
- [ ] **.env file permissions** - Set to `chmod 600 .env`
- [ ] **Ollama localhost only** - Not exposed to internet
- [ ] **MCP servers localhost only** - No external access
- [ ] **Firewall configured** - Block external access to ports 11434
- [ ] **Run as limited user** - Not as root if possible
- [ ] **All outgoing has disclosure** - "Sent via autonomous AI employee"
- [ ] **Logs don't contain sensitive data** - Emails/amounts masked
- [ ] **HTTPS for SMTP** - Use TLS/SSL for email
- [ ] **Backup encryption** - Encrypt backup files
- [ ] **Audit trail enabled** - All actions logged to JSON
- [ ] **Rate limits active** - Prevent abuse
- [ ] **Content filtering enabled** - Forbidden patterns blocked
- [ ] **HITL approvals enabled** - High-value actions require approval

### Runtime Security

**1. Monitor for suspicious activity:**
```bash
# Watch for blocked actions
tail -f memory/Logs/$(date +%Y-%m-%d).json | jq 'select(.result == "blocked")'
```

**2. Review approval requests regularly:**
```bash
# List pending approvals
ls memory/Pending_Approval/

# Review high-risk actions
find memory/Pending_Approval/ -name "approval_request.md" -exec grep -l "HIGH" {} \;
```

**3. Check rate limit usage:**
```bash
# Monitor daily counts
cat memory/Logs/daily_counts.json | jq .
```

---

## Performance Tuning

### Ollama Optimization

**For faster response times:**
```bash
# Use smaller model
ollama pull llama3.2:3b  # Faster but less capable

# Use GPU acceleration (if available)
ollama serve --gpu
```

**For better capability:**
```bash
# Use larger model
ollama pull llama3.1:70b  # Slower but more capable

# Increase context window
export OLLAMA_CONTEXT_SIZE=8192
```

### Python Optimization

**Increase worker threads:**
```bash
# Set in .env
export TASK_WORKERS=4
```

**Reduce memory usage:**
```bash
# Limit Ralph Loop iterations
export RALPH_MAX_ITERATIONS=10
```

---

## Next Steps

After deployment:

1. **Run validation script:**
   ```bash
   python validate_gold.py
   ```

2. **Execute master test checklist:**
   - See `MASTER_TESTING_CHECKLIST.md`
   - Run all 10 critical test cases

3. **Monitor for 24 hours:**
   - Check dashboard regularly
   - Review logs for errors
   - Verify approvals processing

4. **Scale as needed:**
   - Add more Ollama models
   - Increase rate limits
   - Add more watchers

---

## Support

**Documentation:**
- `README.md` - Project overview
- `Company_Handbook.md` - Employee handbook
- `DEPLOYMENT_GUIDE.md` - This guide
- `HITL_APPROVAL_SYSTEM_SUMMARY.md` - Approval system
- `GOLD_TIER_FINAL_TESTING.md` - Test scenarios

**Logs:**
- `memory/Logs/YYYY-MM-DD.json` - Daily action logs
- `orchestrator.log` - Orchestrator output
- `watchdog.log` - Watchdog output
- `ollama.log` - Ollama output

**Getting Help:**
- Check logs first
- Run validation script
- Review troubleshooting section
- Check GitHub issues

---

*Deployment Guide - Gold Tier v1.0*
*Last Updated: 2026-03-05*
*Status: Production Ready*
