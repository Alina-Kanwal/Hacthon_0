#!/usr/bin/env python3
"""
Digital FTE Brain – Analytics & Real-Time Updates (Silver Tier++)

Processes tasks using local Ollama LLM with advanced features:
- Chain-of-thought reasoning (step-by-step thinking)
- Self-correction loop (fixes incomplete responses)
- Multi-step workflow support
- Real-time analytics & daily statistics
- Dashboard updates with metrics
- Pending task tracking

Features:
- Ralph Wiggum Stop hook with multi-step support
- Self-correction: detects incomplete responses and re-prompts
- Chain-of-thought: forces LLM to think step-by-step
- Analytics: tracks tasks, timing, bottlenecks
- Daily statistics with date filtering
- Enhanced CEO Briefing

Usage:
    python brain.py <path_to_markdown_file> [channel]

Silver Tier++ Additions:
- Chain-of-thought reasoning
- Self-correction loop
- Multi-step workflow detection
- Pending task tracking
- Real-time analytics (NEW)
- Daily statistics tracking (NEW)
- Bottleneck detection (NEW)

Security Notes:
    - NEVER commit .env file to version control
    - Use Gmail App Passwords, not regular passwords
    - All data stays local (memory/ folder)
    - Ollama runs locally, no external API calls
"""

import os
import sys
import json
import shutil
import re
import traceback
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
import time

# Fix Windows encoding issue
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

try:
    from openai import OpenAI
except ImportError:
    print("Error: openai library not installed")
    print("   Run: pip install openai")
    sys.exit(1)

# ==============================================================================
# CONFIGURATION
# ==============================================================================
OLLAMA_BASE_URL = "http://localhost:11434/v1"
OLLAMA_API_KEY = "ollama"  # Dummy key for Ollama
MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
MAX_ITERATIONS = 10
SELF_CORRECTION_ENABLED = True
MAX_SELF_CORRECTIONS = 3

# ==============================================================================
# DIRECTORIES
# ==============================================================================
MEMORY_DIR = Path("memory")
INBOX_DIR = MEMORY_DIR / "Inbox"
WHATSAPP_INBOX_DIR = MEMORY_DIR / "WhatsApp_Inbox"
NEEDS_ACTION_DIR = MEMORY_DIR / "Needs_Action"
DONE_DIR = MEMORY_DIR / "Done"
LOGS_DIR = MEMORY_DIR / "Logs"
SKILLS_DIR = MEMORY_DIR / "skills"
DASHBOARD_PATH = MEMORY_DIR / "Dashboard.md"
BRAIN_LOG_PATH = LOGS_DIR / "brain-log.md"
ANALYTICS_PATH = MEMORY_DIR / "analytics.json"
PENDING_TASKS_PATH = MEMORY_DIR / "pending_multistep_tasks.md"

# ==============================================================================
# COMPLETION PHRASES (Ralph Wiggum Stop Hook)
# ==============================================================================
COMPLETION_PHRASES = [
    "move_to:",
    "i'm done",
    "task complete",
    "processing complete",
    "workflow complete"
]

# ==============================================================================
# LLM PROMPTS
# ==============================================================================
CHAIN_OF_THOUGHT_SYSTEM_PROMPT = """You are a proactive AI employee with advanced reasoning capabilities. You process tasks, emails, and messages independently.

## Step 1: READ & UNDERSTAND
- Read the entire input carefully
- Identify the type (email, WhatsApp message, task)
- Note the sender/author if available
- Extract key information and questions

## Step 2: ANALYZE CONTEXT
- What is the urgency? (urgent, asap, today, deadline, emergency)
- What action is required? (reply, review, acknowledgment, delegation)
- What is the domain? (sales, support, technical, general)
- Are there multiple steps needed?

## Step 3: PLAN ACTIONS
- List the specific actions needed
- Determine who needs to be involved
- Estimate priority level (1-10)
- Decide if this can be completed now or needs multi-step handling

## Step 4: EXECUTE REASONING
- Based on the analysis, classify where this should go
- Score the priority (1=archive, 5=normal, 10=critical)
- Determine if a reply is needed
- Extract the key insight for the CEO

## Step 5: OUTPUT FORMAT
You MUST output in this exact format:

MOVE_TO: [Needs_Action or Done]
TASK_NAME: [Brief descriptive title]
TASK_STATUS: [Current status]
SUMMARY: [One-line summary of what this is]
INSIGHT: [Key point for CEO - business impact, action needed, etc.]
REPLY_DRAFT: [Draft reply if needed, otherwise write "No reply needed"]
PRIORITY_SCORE: [1-10 number]
MULTI_STEP_NEEDED: [true or false]
NEXT_STEPS: [If multi-step, list remaining steps separated by |. If not, write "None"]

Example:
MOVE_TO: Needs_Action
TASK_NAME: Customer Pricing Inquiry
TASK_STATUS: Awaiting Information
SUMMARY: Enterprise customer requesting pricing for 100 users
INSIGHT: $100k+ sales opportunity - needs timely response
REPLY_DRAFT: Dear Customer, Thank you for your interest in our enterprise pricing...
PRIORITY_SCORE: 7
MULTI_STEP_NEEDED: false
NEXT_STEPS: None

Another example (multi-step):
MOVE_TO: Needs_Action
TASK_NAME: Urgent Client Meeting Preparation
TASK_STATUS: Planning Required
SUMMARY: Critical client meeting tomorrow requires preparation and coordination
INSIGHT: High-value contract renewal - immediate attention required
REPLY_DRAFT: I'll prepare the meeting materials and circulate the agenda...
PRIORITY_SCORE: 9
MULTI_STEP_NEEDED: true
NEXT_STEPS: Prepare meeting materials | Schedule meeting room | Send agenda to attendees | Draft contract renewal proposal

Remember: Always output ALL fields. Be specific and professional.
"""

SELF_CORRECTION_PROMPT = """Your previous response was incomplete. Please provide the missing fields in the exact format required:

{missing_fields}

Complete your response with ALL required fields:
MOVE_TO: Needs_Action or Done
TASK_NAME: Brief title
TASK_STATUS: Current status
SUMMARY: One-line summary
INSIGHT: Key point for CEO
REPLY_DRAFT: Draft reply or "No reply needed"
PRIORITY_SCORE: 1-10
MULTI_STEP_NEEDED: true or false
NEXT_STEPS: List steps or "None"

Provide ONLY the missing fields in the correct format.
"""


# ==============================================================================
# ANALYTICS MANAGER
# ==============================================================================
class AnalyticsManager:
    """Tracks and reports on Digital FTE performance metrics."""

    def __init__(self):
        self.analytics_file = ANALYTICS_PATH
        self.data = self.load_analytics()

    def load_analytics(self) -> Dict[str, Any]:
        """Load analytics from JSON file."""
        if self.analytics_file.exists():
            try:
                with open(self.analytics_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"⚠️ Could not load analytics: {e}")

        # Default structure
        return {
            "tasks_processed": [],
            "daily_stats": {},
            "bottlenecks": [],
            "start_date": datetime.now().strftime("%Y-%m-%d")
        }

    def save_analytics(self):
        """Save analytics to JSON file."""
        try:
            with open(self.analytics_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2)
        except Exception as e:
            print(f"⚠️ Could not save analytics: {e}")

    def record_task(self, task_info: Dict[str, Any]):
        """Record a completed task with metrics."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        date_str = datetime.now().strftime("%Y-%m-%d")

        # Add to tasks_processed
        self.data["tasks_processed"].append({
            "timestamp": timestamp,
            "date": date_str,
            "task_name": task_info.get("task_name", "Unknown"),
            "priority": task_info.get("priority_score", 5),
            "multi_step": task_info.get("multi_step_needed", False),
            "iterations": task_info.get("iterations", 0),
            "corrections": task_info.get("corrections", 0),
            "processing_time": task_info.get("processing_time", 0),
            "destination": task_info.get("destination", "Unknown"),
            "channel": task_info.get("channel", "Unknown"),
            "reply_generated": task_info.get("reply_draft") is not None
        })

        # Update daily stats
        if date_str not in self.data["daily_stats"]:
            self.data["daily_stats"][date_str] = {
                "total_tasks": 0,
                "urgent_tasks": 0,
                "multi_step_tasks": 0,
                "replies_generated": 0,
                "total_iterations": 0,
                "total_corrections": 0,
                "avg_priority": 0,
                "avg_processing_time": 0
            }

        stats = self.data["daily_stats"][date_str]
        stats["total_tasks"] += 1

        if task_info.get("priority_score", 5) >= 7:
            stats["urgent_tasks"] += 1

        if task_info.get("multi_step_needed", False):
            stats["multi_step_tasks"] += 1

        if task_info.get("reply_draft"):
            stats["replies_generated"] += 1

        stats["total_iterations"] += task_info.get("iterations", 0)
        stats["total_corrections"] += task_info.get("corrections", 0)

        # Update averages
        if stats["total_tasks"] > 0:
            stats["avg_priority"] = sum(
                t["priority"] for t in self.data["tasks_processed"]
                if t["date"] == date_str
            ) / stats["total_tasks"]
            stats["avg_processing_time"] = sum(
                t["processing_time"] for t in self.data["tasks_processed"]
                if t["date"] == date_str
            ) / stats["total_tasks"]

        # Detect bottlenecks
        self.detect_bottlenecks()

        self.save_analytics()

    def detect_bottlenecks(self):
        """Detect and report bottlenecks in the system."""
        today = datetime.now().strftime("%Y-%m-%d")
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

        # Check today's urgent tasks
        todays_urgent = [
            t for t in self.data["tasks_processed"]
            if t["date"] == today and t["priority"] >= 7
        ]

        # Check yesterday's urgent tasks (still pending?)
        yesterdays_urgent = [
            t for t in self.data["tasks_processed"]
            if t["date"] == yesterday and t["priority"] >= 7
        ]

        # Update bottlenecks
        self.data["bottlenecks"] = []

        if len(todays_urgent) > 5:
            self.data["bottlenecks"].append({
                "type": "High Urgency Volume",
                "description": f"{len(todays_urgent)} urgent tasks processed today",
                "severity": "MEDIUM",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })

        if len(todays_urgent) > 10:
            self.data["bottlenecks"].append({
                "type": "Urgency Overload",
                "description": f"{len(todays_urgent)} urgent tasks - consider prioritization",
                "severity": "HIGH",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })

        # Check for high iteration counts
        high_iteration_tasks = [
            t for t in self.data["tasks_processed"]
            if t["date"] == today and t["iterations"] > 5
        ]

        if high_iteration_tasks:
            self.data["bottlenecks"].append({
                "type": "Complex Tasks",
                "description": f"{len(high_iteration_tasks)} tasks required 5+ iterations",
                "severity": "INFO",
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })

    def get_daily_stats(self, date: str = None) -> Dict[str, Any]:
        """Get statistics for a specific date (default: today)."""
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")

        return self.data["daily_stats"].get(date, {
            "total_tasks": 0,
            "urgent_tasks": 0,
            "multi_step_tasks": 0,
            "replies_generated": 0,
            "total_iterations": 0,
            "total_corrections": 0,
            "avg_priority": 0,
            "avg_processing_time": 0
        })

    def get_todays_stats(self) -> Dict[str, Any]:
        """Get today's statistics."""
        return self.get_daily_stats()


class DigitalFTEBrain:
    """Central reasoning engine with analytics and real-time updates."""

    def __init__(self, model: str = MODEL):
        self.client = OpenAI(
            base_url=OLLAMA_BASE_URL,
            api_key=OLLAMA_API_KEY
        )
        self.model = model
        self.analytics = AnalyticsManager()
        self.task_name = None
        self.summary = None
        self.insight = None
        self.reply_draft = None
        self.priority_score = 5
        self.multi_step_needed = False
        self.next_steps = []
        self.correction_count = 0
        self.start_time = None

    # ==============================================================================
    # FILE OPERATIONS
    # ==============================================================================
    def read_file(self, file_path: str) -> str:
        """Read file content safely."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            self.log_to_brain_log(f"❌ Error reading file: {e}")
            return ""

    def route_file(self, source_path: str, destination_folder: str, urgency: str = "MEDIUM") -> str:
        """Move file to appropriate destination folder."""
        source = Path(source_path)
        if not source.exists():
            raise FileNotFoundError(f"Source file not found: {source_path}")

        filename = source.name

        folder_map = {
            "Needs_Action": NEEDS_ACTION_DIR,
            "Done": DONE_DIR,
            "Inbox": INBOX_DIR
        }
        dest_dir = folder_map.get(destination_folder, NEEDS_ACTION_DIR)
        dest_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        urgency_prefix = {
            "HIGH": "🔴",
            "MEDIUM": "🟡",
            "LOW": "🟢"
        }.get(urgency, "🟡")

        new_filename = f"{timestamp}_{urgency_prefix}_{filename}"
        destination = dest_dir / new_filename

        shutil.move(str(source), str(destination))
        return str(destination)

    # ==============================================================================
    # LOGGING
    # ==============================================================================
    def log_to_brain_log(self, message: str):
        """Write to brain-log.md with timestamp."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"\n## [{timestamp}] {message}\n"

        print(log_entry.strip())

        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        try:
            with open(BRAIN_LOG_PATH, 'a', encoding='utf-8') as f:
                f.write(log_entry)
        except Exception as e:
            print(f"Failed to write to log file: {e}")

    # ==============================================================================
    # PARSING
    # ==============================================================================
    def parse_commands(self, response: str) -> Dict[str, Any]:
        """Parse structured commands from LLM response."""
        commands = {
            'move_to': None,
            'task_name': None,
            'task_status': None,
            'summary': None,
            'insight': None,
            'reply_draft': None,
            'priority_score': 5,
            'multi_step_needed': False,
            'next_steps': []
        }

        # Extract MOVE_TO
        move_match = re.search(r'MOVE_TO:\s*(\w+)', response, re.IGNORECASE)
        if move_match:
            commands['move_to'] = move_match.group(1).strip()

        # Extract TASK_NAME
        task_match = re.search(r'TASK_NAME:\s*(.+?)(?:\n|TASK_STATUS|SUMMARY|INSIGHT|$)', response, re.IGNORECASE)
        if task_match:
            commands['task_name'] = task_match.group(1).strip()

        # Extract TASK_STATUS
        status_match = re.search(r'TASK_STATUS:\s*(.+?)(?:\n|SUMMARY|INSIGHT|$)', response, re.IGNORECASE)
        if status_match:
            commands['task_status'] = status_match.group(1).strip()

        # Extract SUMMARY
        summary_match = re.search(r'SUMMARY:\s*(.+?)(?:\n|INSIGHT|REPLY_DRAFT|PRIORITY|$)', response, re.IGNORECASE)
        if summary_match:
            commands['summary'] = summary_match.group(1).strip()

        # Extract INSIGHT
        insight_match = re.search(r'INSIGHT:\s*(.+?)(?:\n|REPLY_DRAFT|PRIORITY|MULTI_STEP|NEXT_STEPS|$)', response, re.IGNORECASE)
        if insight_match:
            commands['insight'] = insight_match.group(1).strip()

        # Extract REPLY_DRAFT (can be multi-line)
        reply_match = re.search(r'REPLY_DRAFT:\s*["\']?(.+?)["\']?\s*(?=\n|PRIORITY|MULTI_STEP|NEXT_STEPS|I\'m done)', response, re.IGNORECASE | re.DOTALL)
        if reply_match:
            commands['reply_draft'] = reply_match.group(1).strip()

        # Extract PRIORITY_SCORE
        priority_match = re.search(r'PRIORITY_SCORE:\s*(\d+)', response, re.IGNORECASE)
        if priority_match:
            commands['priority_score'] = int(priority_match.group(1))

        # Extract MULTI_STEP_NEEDED
        multistep_match = re.search(r'MULTI_STEP_NEEDED:\s*(true|false)', response, re.IGNORECASE)
        if multistep_match:
            commands['multi_step_needed'] = multistep_match.group(1).lower() == 'true'

        # Extract NEXT_STEPS
        nextsteps_match = re.search(r'NEXT_STEPS:\s*(.+?)(?:\n|I\'m done|TASK_COMPLETE|$)', response, re.IGNORECASE | re.DOTALL)
        if nextsteps_match:
            steps_text = nextsteps_match.group(1).strip()
            # Parse numbered or bulleted steps
            steps = re.findall(r'[\d\-\*]+\.?\s*(.+?)(?:\n|$)', steps_text)
            if steps:
                commands['next_steps'] = [s[0].strip() for s in steps]
            else:
                commands['next_steps'] = [steps_text]

        return commands

    def is_complete(self, response: str) -> bool:
        """Check if response contains completion signal."""
        response_lower = response.lower()
        return any(phrase in response_lower for phrase in COMPLETION_PHRASES)

    def validate_response(self, response: str) -> tuple:
        """Validate response and return (is_valid, missing_fields)."""
        required_fields = {
            'MOVE_TO': r'MOVE_TO:',
            'TASK_NAME': r'TASK_NAME:',
            'SUMMARY': r'SUMMARY:',
            'INSIGHT': r'INSIGHT:',
            'PRIORITY_SCORE': r'PRIORITY_SCORE:\s*\d'
        }

        missing = []
        for field_name, pattern in required_fields.items():
            if not re.search(pattern, response, re.IGNORECASE):
                missing.append(field_name)

        return len(missing) == 0, missing

    # ==============================================================================
    # OLLAMA INTERACTION
    # ==============================================================================
    def think(self, content: str, filename: str, iteration: int, context: str = "") -> str:
        """Call Ollama LLM with chain-of-thought reasoning.

        PERFORMANCE: Ollama calls take 5-30 seconds depending on model size.
        Limit iterations to MAX_ITERATIONS (10) to prevent infinite loops.
        Consider caching frequent queries if performance issues arise.

        SECURITY: Content is processed locally by Ollama on localhost.
        No data leaves your machine. All processing stays in-memory.
        """
        try:
            messages = [
                {"role": "system", "content": CHAIN_OF_THOUGHT_SYSTEM_PROMPT},
                {"role": "user", "content": f"Process this task:\n\nFile: {filename}\n\nContent:\n{content}\n\n{context}"}
            ]

            # SECURITY: Truncate content if too long (>50KB) to prevent memory issues
            if len(content) > 50000:
                content = content[:50000] + "\n\n[Content truncated for security...]"

            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=2000,
                temperature=0.7
            )

            return response.choices[0].message.content

        except Exception as e:
            self.log_to_brain_log(f"❌ Ollama error: {e}")
            return ""

    def self_correct(self, original_response: str, missing_fields: List[str]) -> str:
        """Re-prompt Ollama to fix incomplete response."""
        self.correction_count += 1
        self.log_to_brain_log(f"🔄 Self-correction #{self.correction_count}: Missing {', '.join(missing_fields)}")

        correction_prompt = SELF_CORRECTION_PROMPT.format(
            missing_fields=', '.join(missing_fields)
        )

        try:
            messages = [
                {"role": "system", "content": CHAIN_OF_THOUGHT_SYSTEM_PROMPT},
                {"role": "assistant", "content": original_response},
                {"role": "user", "content": correction_prompt}
            ]

            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=2000,
                temperature=0.5  # Lower temperature for corrections
            )

            return response.choices[0].message.content

        except Exception as e:
            self.log_to_brain_log(f"❌ Self-correction error: {e}")
            return original_response

    # ==============================================================================
    # DASHBOARD UPDATES
    # ==============================================================================
    def update_dashboard(self, commands: Dict[str, Any]):
        """Update Dashboard.md with latest information including analytics."""
        try:
            dashboard_content = ""

            if DASHBOARD_PATH.exists():
                dashboard_content = DASHBOARD_PATH.read_text(encoding='utf-8')

            # Get today's stats
            todays_stats = self.analytics.get_todays_stats()

            # Create analytics section
            analytics_section = f"""

## Analytics

### Today's Performance ({datetime.now().strftime("%Y-%m-%d")})

| Metric | Value |
|--------|-------|
| **Tasks Processed** | {todays_stats['total_tasks']} |
| **Urgent Tasks** | {todays_stats['urgent_tasks']} |
| **Multi-Step Tasks** | {todays_stats['multi_step_tasks']} |
| **Replies Generated** | {todays_stats['replies_generated']} |
| **Avg Priority Score** | {todays_stats['avg_priority']:.1f}/10 |
| **Avg Processing Time** | {todays_stats['avg_processing_time']:.1f}s |
| **Total Iterations** | {todays_stats['total_iterations']} |
| **Self-Corrections** | {todays_stats['total_corrections']} |

"""

            # Check for bottlenecks
            if self.analytics.data.get("bottlenecks"):
                bottlenecks_section = "\n### ⚠️ Bottlenecks Detected\n\n"
                for bottleneck in self.analytics.data["bottlenecks"]:
                    bottlenecks_section += f"- **{bottleneck['type']}** ({bottleneck['severity']}): {bottleneck['description']}\n"

                if bottlenecks_section.strip():
                    analytics_section += bottlenecks_section

            # Check if Pending Multi-Step Tasks section exists
            pending_section = "## Pending Multi-Step Tasks"

            if commands.get('multi_step_needed') and commands.get('move_to') == 'Needs_Action':
                # Create new pending task entry
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                priority_emoji = {
                    'HIGH': '🔴',
                    'MEDIUM': '🟡',
                    'LOW': '🟢'
                }.get(self.get_urgency_level(commands.get('priority_score', 5)), '🟡')

                pending_entry = f"""
### {priority_emoji} {commands.get('task_name', 'Unknown Task')} – {timestamp}
- **Status:** {commands.get('task_status', 'Unknown')}
- **Priority:** {commands.get('priority_score', 5)}/10
- **Summary:** {commands.get('summary', 'No summary')}
- **Remaining Steps:** {', '.join(commands.get('next_steps', ['TBD']))}

---

"""

                # Check if section exists
                if pending_section in dashboard_content:
                    # Append to existing section
                    dashboard_content = dashboard_content.replace(
                        pending_section,
                        pending_section + pending_entry
                    )
                else:
                    # Create new section
                    section_header = f"""

## Pending Multi-Step Tasks

Tasks requiring multiple actions are tracked here:

"""
                    dashboard_content = dashboard_content.replace(
                        "## Latest CEO Briefing",
                        section_header + pending_entry + "\n## Latest CEO Briefing"
                    )

            # Update or add Analytics section
            analytics_marker = "## Analytics"

            if analytics_marker in dashboard_content:
                # Replace existing Analytics section
                # Find the start and end of the section
                start_idx = dashboard_content.find(analytics_marker)
                end_idx = dashboard_content.find("\n## ", start_idx + 1)

                if start_idx != -1 and end_idx != -1:
                    dashboard_content = (
                        dashboard_content[:start_idx] +
                        analytics_section +
                        dashboard_content[end_idx:]
                    )
                else:
                    # Append to end if no next section found
                    dashboard_content += analytics_section
            else:
                # Add new Analytics section before CEO Briefing
                dashboard_content = dashboard_content.replace(
                    "## Latest CEO Briefing",
                    analytics_section + "\n## Latest CEO Briefing"
                )

            # Write updated dashboard
            DASHBOARD_PATH.write_text(dashboard_content, encoding='utf-8')
            self.log_to_brain_log(f"✅ Dashboard updated with analytics")

        except Exception as e:
            self.log_to_brain_log(f"⚠️ Failed to update dashboard: {e}")

    def update_ceo_briefing(self, task_name: str, summary: str, insight: str):
        """Update CEO Briefing section in Dashboard."""
        try:
            dashboard_content = ""

            if DASHBOARD_PATH.exists():
                dashboard_content = DASHBOARD_PATH.read_text(encoding='utf-8')

            # Create new briefing entry
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            briefing_entry = f"""

### 📋 {task_name} – {timestamp}
**Summary:** {summary}

**💡 Insight:** {insight}

---

"""

            # Find and update Latest CEO Briefing section
            briefing_section = "## Latest CEO Briefing"

            if briefing_section in dashboard_content:
                dashboard_content = dashboard_content.replace(
                    briefing_section,
                    briefing_section + briefing_entry
                )
            else:
                # Create section if it doesn't exist
                dashboard_content += f"\n\n## Latest CEO Briefing\n{briefing_entry}\n"

            DASHBOARD_PATH.write_text(dashboard_content, encoding='utf-8')
            self.log_to_brain_log(f"✅ CEO Briefing updated: {task_name}")

        except Exception as e:
            self.log_to_brain_log(f"⚠️ Failed to update CEO Briefing: {e}")

    def get_urgency_level(self, score: int) -> str:
        """Convert priority score to urgency level."""
        if score >= 9:
            return "HIGH"
        elif score >= 7:
            return "HIGH"
        elif score >= 5:
            return "MEDIUM"
        else:
            return "LOW"

    # ==============================================================================
    # MAIN PROCESSING
    # ==============================================================================
    def process(self, file_path: str, channel: str = "Unknown") -> Dict[str, Any]:
        """Process a file with chain-of-thought, self-correction, and analytics."""
        self.start_time = time.time()

        try:
            self.log_to_brain_log(f"🧠 STARTING MULTI-STEP PROCESSING: {file_path}")

            # Read file
            content = self.read_file(file_path)
            if not content:
                raise ValueError("File is empty or cannot be read")

            filename = Path(file_path).name

            # Determine if this is an email
            is_email = filename.startswith("email_") or "Email:" in content[:500] or "subject:" in content[:500].lower()

            # Determine initial urgency
            content_lower = content.lower()
            if any(kw in content_lower for kw in ['urgent', 'asap', 'today', 'emergency', 'deadline']):
                urgency = "HIGH"
            else:
                urgency = "MEDIUM"

            self.log_to_brain_log(f"📊 Type: {'Email' if is_email else 'Task/Message'} | Urgency: {urgency}")

            # Ralph Wiggum Stop Hook with Self-Correction
            iteration = 0
            context = f"Channel: {channel}\nIs Email: {is_email}\nInitial Urgency: {urgency}"
            destination = None

            while iteration < MAX_ITERATIONS:
                iteration += 1
                self.log_to_brain_log(f"🔄 Iteration {iteration}/{MAX_ITERATIONS}")

                # Call LLM
                response = self.think(content, filename, iteration, context)
                self.log_to_brain_log(f"🤖 LLM Response (iteration {iteration}):\n{response[:1000]}")

                # Validate response
                is_valid, missing_fields = self.validate_response(response)

                if not is_valid and SELF_CORRECTION_ENABLED and self.correction_count < MAX_SELF_CORRECTIONS:
                    self.log_to_brain_log(f"⚠️ Incomplete response, triggering self-correction...")
                    response = self.self_correct(response, missing_fields)
                    self.log_to_brain_log(f"🤖 Corrected Response:\n{response[:1000]}")

                    # Re-validate
                    is_valid, missing_fields = self.validate_response(response)

                # Parse commands from response
                commands = self.parse_commands(response)
                self.log_to_brain_log(f"📋 Parsed commands: {commands}")

                # Check for completion
                if self.is_complete(response):
                    self.log_to_brain_log(f"✅ TASK COMPLETE (Ralph Wiggum Stop Hook triggered)")
                    break

                # Add response to context for next iteration
                context += f"\n[Previous LLM response: {response[:500]}]"

            # Check if we hit max iterations
            if iteration >= MAX_ITERATIONS:
                self.log_to_brain_log(f"⚠️ Reached max iterations ({MAX_ITERATIONS}), stopping")

            # Calculate processing time
            processing_time = time.time() - self.start_time

            # Extract outputs
            self.task_name = commands.get('task_name', 'Unknown Task')
            self.summary = commands.get('summary', 'Processing...')
            self.insight = commands.get('insight', 'Analyzing...')
            self.reply_draft = commands.get('reply_draft')
            self.priority_score = commands.get('priority_score', 5)
            self.multi_step_needed = commands.get('multi_step_needed', False)
            self.next_steps = commands.get('next_steps', [])

            # Route file
            move_to = commands.get('move_to', 'Needs_Action')
            if move_to:
                destination = self.route_file(file_path, move_to, urgency)
                self.log_to_brain_log(f"📁 File moved to: {destination}")

            # Record task in analytics
            task_info = {
                "task_name": self.task_name,
                "priority_score": self.priority_score,
                "multi_step_needed": self.multi_step_needed,
                "iterations": iteration,
                "corrections": self.correction_count,
                "processing_time": processing_time,
                "destination": destination,
                "channel": channel,
                "reply_draft": self.reply_draft
            }
            self.analytics.record_task(task_info)

            # Update dashboard with analytics
            self.update_dashboard(commands)

            # Update CEO Briefing
            if self.task_name and self.summary and self.insight:
                self.update_ceo_briefing(self.task_name, self.summary, self.insight)

            # Log reply draft if generated
            if self.reply_draft:
                self.log_to_brain_log(f"✉️ Reply Draft Generated:\n{self.reply_draft}")

            # Log multi-step info
            if self.multi_step_needed:
                self.log_to_brain_log(f"📊 Multi-Step Task: {len(self.next_steps)} remaining steps")
                for i, step in enumerate(self.next_steps, 1):
                    self.log_to_brain_log(f"   {i}. {step}")

            return {
                "status": "success",
                "destination": destination,
                "task_name": self.task_name,
                "summary": self.summary,
                "insight": self.insight,
                "reply_draft": self.reply_draft,
                "priority_score": self.priority_score,
                "multi_step_needed": self.multi_step_needed,
                "next_steps": self.next_steps,
                "iterations": iteration,
                "corrections": self.correction_count,
                "processing_time": processing_time
            }

        except Exception as e:
            # API FALLBACK: Move to Needs_Action with error note
            error_msg = f"❌ Processing failed: {e}"
            self.log_to_brain_log(error_msg)
            self.log_to_brain_log(f"📋 Traceback: {traceback.format_exc()}")

            # Fallback: Move to Needs_Action with note
            try:
                if Path(file_path).exists():
                    content = self.read_file(file_path)
                    error_note = f"""

---
**⚠️ PROCESSING ERROR**

An error occurred during processing:
{str(e)}

This task has been moved to Needs_Action for manual review.

---

*Error occurred at: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}*
"""
                    # Append error to file
                    with open(file_path, 'a', encoding='utf-8') as f:
                        f.write(error_note)

                    # Move to Needs_Action
                    destination = self.route_file(file_path, "Needs_Action", "MEDIUM")

                    return {
                        "status": "fallback",
                        "destination": destination,
                        "error": str(e)
                    }
            except Exception as fallback_error:
                self.log_to_brain_log(f"❌ Fallback also failed: {fallback_error}")
                return {
                    "status": "error",
                    "error": str(e)
                }


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
def main():
    """CLI entry point."""
    if len(sys.argv) < 2:
        print("Usage: python brain.py <path_to_markdown_file> [channel]")
        sys.exit(1)

    file_path = sys.argv[1]
    channel = sys.argv[2] if len(sys.argv) > 2 else "Unknown"

    print("=" * 70)
    print("🧠 Digital FTE Brain – Analytics & Real-Time Updates")
    print("🔄 Chain-of-Thought + Self-Correction + Analytics")
    print("🛡️ API Fallback: Moves to Needs_Action on error")
    print("=" * 70)

    # Check Ollama connection
    try:
        brain = DigitalFTEBrain()
        # Test connection
        brain.client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": "test"}],
            max_tokens=1
        )
        print(f"✅ Connected to Ollama (model: {MODEL})")
    except Exception as e:
        print(f"❌ Cannot connect to Ollama: {e}")
        print(f"   Make sure Ollama is running: ollama serve")
        print(f"   And model is pulled: ollama run {MODEL}")
        sys.exit(1)

    # Process the file
    result = brain.process(file_path, channel)

    print("-" * 70)
    if result["status"] == "success":
        print("✅ Processing complete!")
        print(f"   Destination: {result.get('destination', 'Unknown')}")
        print(f"   Task: {result.get('task_name', 'Unknown')}")
        print(f"   Summary: {result.get('summary', 'Unknown')}")
        print(f"   Insight: {result.get('insight', 'Unknown')}")
        print(f"   Priority: {result.get('priority_score', 5)}/10")
        print(f"   Processing Time: {result.get('processing_time', 0):.2f}s")
        print(f"   Multi-Step: {result.get('multi_step_needed', False)}")
        if result.get('reply_draft'):
            print(f"   Reply Draft: {result.get('reply_draft', '')[:50]}...")
        if result.get('next_steps'):
            print(f"   Next Steps: {', '.join(result.get('next_steps', []))}")
        print(f"   Iterations: {result.get('iterations', 0)}")
        print(f"   Self-Corrections: {result.get('corrections', 0)}")
        print(f"\n📊 Analytics Updated: Check Dashboard.md for today's stats")
    elif result["status"] == "fallback":
        print("⚠️ Processing failed, but file saved to Needs_Action")
        print(f"   Destination: {result.get('destination', 'Unknown')}")
        print(f"   Error: {result.get('error', 'Unknown')}")
        print("   Check the file for error details and retry manually")
    else:
        print("❌ Processing failed!")

    print("-" * 70)
    print(f"✅ Complete. Check {DASHBOARD_PATH} for analytics and updates.")


if __name__ == "__main__":
    main()
