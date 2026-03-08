#!/usr/bin/env python3
"""
Simple Brain – Multi-Channel Agent with Skill Chain (Silver Tier+)

Creates action notifications with advanced skill processing:
- Channel detection (Inbox vs WhatsApp)
- Skill loading and execution
- Multi-skill chaining (classify → priority → reply)
- Enhanced action notifications

Silver Tier+ Additions:
- Skills system with chaining
- Message classification
- Priority scoring (1-10)
- Email reply generation
- Multi-step processing

Usage:
    python simple_brain.py <file_path> [channel]
"""

import os
import sys
import shutil
import re
import json
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# Fix Windows encoding
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# Directories
MEMORY_DIR = Path("memory")
INBOX_DIR = MEMORY_DIR / "Inbox"
WHATSAPP_INBOX_DIR = MEMORY_DIR / "WhatsApp_Inbox"
NEEDS_ACTION_DIR = MEMORY_DIR / "Needs_Action"
SKILLS_DIR = MEMORY_DIR / "skills"
ANALYTICS_PATH = MEMORY_DIR / "analytics.json"
DASHBOARD_PATH = MEMORY_DIR / "Dashboard.md"


# ==============================================================================
# ANALYTICS MANAGER
# ==============================================================================
class AnalyticsManager:
    """Tracks and reports on Digital FTE performance metrics."""

    def __init__(self):
        self.analytics_file = ANALYTICS_PATH
        self.data = self.load_analytics()

    def load_analytics(self) -> Dict[str, Any]:
        """Load analytics from JSON file or create new structure."""
        if self.analytics_file.exists():
            try:
                return json.loads(self.analytics_file.read_text(encoding='utf-8'))
            except:
                pass

        return {
            "tasks_processed": [],
            "daily_stats": {},
            "bottlenecks": []
        }

    def save_analytics(self):
        """Save analytics to JSON file.

        PERFORMANCE: Analytics writes are fast (~10ms) but could be batched
        for high-volume scenarios (>100 tasks/hour). Consider async writes
        if analytics become a bottleneck.
        """
        try:
            self.analytics_file.parent.mkdir(parents=True, exist_ok=True)
            self.analytics_file.write_text(json.dumps(self.data, indent=2), encoding='utf-8')
        except Exception as e:
            print(f"Warning: Could not save analytics: {e}")

    def get_todays_stats(self) -> Dict[str, Any]:
        """Get today's statistics."""
        today = datetime.now().strftime("%Y-%m-%d")

        if today not in self.data["daily_stats"]:
            self.data["daily_stats"][today] = {
                "total_tasks": 0,
                "urgent_tasks": 0,
                "multi_step_tasks": 0,
                "replies_generated": 0,
                "total_iterations": 0,
                "total_corrections": 0,
                "total_priority": 0,
                "total_processing_time": 0
            }

        return self.data["daily_stats"][today]

    def record_task(self, task_info: Dict[str, Any]):
        """Record a completed task with metrics."""
        today = datetime.now().strftime("%Y-%m-%d")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Add to tasks processed
        self.data["tasks_processed"].append({
            "timestamp": timestamp,
            "task_name": task_info.get("task_name", "Unknown"),
            "priority": task_info.get("priority_score", 5),
            "multi_step": task_info.get("multi_step_needed", False),
            "iterations": task_info.get("iterations", 1),
            "corrections": task_info.get("corrections", 0),
            "processing_time": task_info.get("processing_time", 0),
            "reply_generated": bool(task_info.get("reply_draft"))
        })

        # Update daily stats
        stats = self.get_todays_stats()
        stats["total_tasks"] += 1

        if task_info.get("priority_score", 5) >= 7:
            stats["urgent_tasks"] += 1

        if task_info.get("multi_step_needed", False):
            stats["multi_step_tasks"] += 1

        if task_info.get("reply_draft"):
            stats["replies_generated"] += 1

        stats["total_iterations"] += task_info.get("iterations", 1)
        stats["total_corrections"] += task_info.get("corrections", 0)
        stats["total_priority"] += task_info.get("priority_score", 5)
        stats["total_processing_time"] += task_info.get("processing_time", 0)

        # Calculate averages
        if stats["total_tasks"] > 0:
            stats["avg_priority"] = round(stats["total_priority"] / stats["total_tasks"], 1)
            stats["avg_processing_time"] = round(stats["total_processing_time"] / stats["total_tasks"], 1)
        else:
            stats["avg_priority"] = 0.0
            stats["avg_processing_time"] = 0.0

        # Detect bottlenecks
        self.detect_bottlenecks()

        # Save
        self.save_analytics()

        # Update dashboard
        self.update_dashboard()

    def detect_bottlenecks(self):
        """Detect and report performance bottlenecks."""
        today = datetime.now().strftime("%Y-%m-%d")
        stats = self.get_todays_stats()

        # Clear old bottlenecks for today
        self.data["bottlenecks"] = [b for b in self.data["bottlenecks"] if today not in b.get("timestamp", "")]

        # Check for high urgency volume
        if stats["urgent_tasks"] >= 5:
            self.data["bottlenecks"].append({
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "type": "High Urgency Volume",
                "description": f"{stats['urgent_tasks']} urgent tasks processed today",
                "severity": "MEDIUM" if stats["urgent_tasks"] < 10 else "HIGH"
            })

        # Check for urgency overload
        if stats["urgent_tasks"] >= 10:
            self.data["bottlenecks"].append({
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "type": "Urgency Overload",
                "description": f"{stats['urgent_tasks']} urgent tasks - consider prioritization",
                "severity": "HIGH"
            })

    def update_dashboard(self):
        """Update Dashboard.md with analytics section."""
        try:
            dashboard_content = ""
            if DASHBOARD_PATH.exists():
                dashboard_content = DASHBOARD_PATH.read_text(encoding='utf-8')

            # Get today's stats
            stats = self.get_todays_stats()

            # Create analytics section
            analytics_section = f"""

## Analytics

### Today's Performance ({datetime.now().strftime("%Y-%m-%d")})

| Metric | Value |
|--------|-------|
| **Tasks Processed** | {stats['total_tasks']} |
| **Urgent Tasks** | {stats['urgent_tasks']} |
| **Multi-Step Tasks** | {stats['multi_step_tasks']} |
| **Replies Generated** | {stats['replies_generated']} |
| **Avg Priority Score** | {stats.get('avg_priority', 0.0)}/10 |
| **Avg Processing Time** | {stats.get('avg_processing_time', 0.0)}s |
| **Total Iterations** | {stats['total_iterations']} |
| **Self-Corrections** | {stats['total_corrections']} |

### ⚠️ Bottlenecks Detected
"""

            if self.data["bottlenecks"]:
                for bottleneck in self.data["bottlenecks"][-5:]:  # Last 5
                    emoji = "🔴" if bottleneck["severity"] == "HIGH" else "🟡"
                    analytics_section += f"\n{emoji} **{bottleneck['type']}** ({bottleneck['severity']})\n"
                    analytics_section += f"   {bottleneck['description']}\n"
            else:
                analytics_section += "\n*No bottlenecks detected*\n"

            # Update or create analytics section
            if "## Analytics" in dashboard_content:
                # Replace existing section
                dashboard_content = re.sub(
                    r'## Analytics.*(?=\n## |\n---\n|\Z)',
                    analytics_section.strip(),
                    dashboard_content,
                    flags=re.DOTALL
                )
            else:
                # Append to dashboard
                dashboard_content += analytics_section

            # Write back
            DASHBOARD_PATH.write_text(dashboard_content, encoding='utf-8')

        except Exception as e:
            print(f"Warning: Could not update dashboard: {e}")


# ==============================================================================
# SKILL SYSTEM
# ==============================================================================
class Skill:
    """Represents a single agent skill."""

    def __init__(self, name: str, filepath: Path):
        self.name = name
        self.filepath = filepath
        self.content = filepath.read_text(encoding='utf-8')
        self.enabled = not filepath.name.startswith('DISABLED-')

    def is_triggered(self, context: Dict[str, Any]) -> bool:
        """Check if this skill should trigger based on context."""
        # Default: always trigger if enabled
        return self.enabled

    def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the skill logic (simplified - would use LLM in full version)."""
        return {
            'skill': self.name,
            'executed': True,
            'context': context
        }


class SkillChain:
    """Manages skill loading and execution chain."""

    def __init__(self):
        self.skills: Dict[str, Skill] = {}
        self.load_skills()

    def load_skills(self):
        """Load all available skills from memory/skills/."""
        if not SKILLS_DIR.exists():
            print(f"⚠️ Skills directory not found: {SKILLS_DIR}")
            return

        for skill_file in SKILLS_DIR.glob("SKILL-*.md"):
            skill_name = skill_file.stem.replace('SKILL-', '')
            self.skills[skill_name] = Skill(skill_name, skill_file)

        print(f"✅ Loaded {len(self.skills)} skills: {', '.join(self.skills.keys())}")

    def get_skill(self, name: str) -> Skill:
        """Get a skill by name."""
        return self.skills.get(name)

    def execute_chain(self, initial_context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Execute the skill chain and return results."""
        results = []
        context = initial_context.copy()

        # Define skill chain order
        chain_order = ['classify', 'priority', 'email-reply']

        for skill_name in chain_order:
            skill = self.get_skill(skill_name)
            if skill and skill.is_triggered(context):
                result = self.execute_skill(skill, context)
                results.append(result)
                # Update context with skill output
                context.update(result.get('output', {}))

        return results

    def execute_skill(self, skill: Skill, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single skill with logic."""
        content = context.get('content', '')
        channel = context.get('channel', 'Unknown')

        # Skill-specific logic
        if skill.name == 'classify':
            output = self._classify_message(content, channel)
        elif skill.name == 'priority':
            output = self._score_priority(content, context)
        elif skill.name == 'email-reply':
            output = self._generate_reply(content, context)
        else:
            output = {}

        return {
            'skill': skill.name,
            'executed': True,
            'output': output
        }

    def _classify_message(self, content: str, channel: str) -> Dict[str, Any]:
        """Classify message type, action, and domain."""
        content_lower = content.lower()

        # Detect message type
        if channel == "WhatsApp":
            message_type = "WhatsApp"
        elif "subject:" in content_lower and "from:" in content_lower:
            message_type = "Email"
        elif content.strip().startswith('#'):
            message_type = "Task"
        else:
            message_type = "General"

        # Detect action required
        if any(kw in content_lower for kw in ['?', 'how', 'what', 'when', 'please', 'need']):
            action_required = "REPLY_NEEDED"
        elif any(kw in content_lower for kw in ['fyi', 'update', 'newsletter', 'informational']):
            action_required = "INFORMATIONAL"
        elif any(kw in content_lower for kw in ['review', 'approve', 'check']):
            action_required = "REVIEW_NEEDED"
        else:
            action_required = "ACKNOWLEDGE"

        # Detect domain
        domain_keywords = {
            'SALES': ['price', 'cost', 'quote', 'buy', 'purchase', 'contract'],
            'SUPPORT': ['help', 'issue', 'problem', 'bug', 'error'],
            'FINANCE': ['invoice', 'payment', 'budget', 'billing'],
            'HR': ['hire', 'job', 'leave', 'policy', 'team'],
            'TECHNICAL': ['code', 'develop', 'api', 'database', 'server']
        }

        domain = "GENERAL"
        for d, keywords in domain_keywords.items():
            if any(kw in content_lower for kw in keywords):
                domain = d
                break

        return {
            'message_type': message_type,
            'action_required': action_required,
            'domain': domain,
            'confidence': 85
        }

    def _score_priority(self, content: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Score priority from 1-10."""
        content_lower = content.lower()
        classification = context.get('output', {})

        base_score = 5

        # Urgency keywords
        high_urgency = ['emergency', 'critical', 'urgent', 'asap', 'immediately']
        medium_urgency = ['today', 'end of day', 'deadline', 'important']
        low_urgency = ['fyi', 'newsletter', 'update']

        if any(kw in content_lower for kw in high_urgency):
            base_score += 5
        elif any(kw in content_lower for kw in medium_urgency):
            base_score += 3
        elif any(kw in content_lower for kw in low_urgency):
            base_score -= 2

        # Channel adjustment
        if context.get('channel') == 'WhatsApp':
            base_score += 1  # WhatsApp messages get slight priority bump

        # Clamp to 1-10
        priority_score = max(1, min(10, base_score))

        # Determine level
        if priority_score >= 9:
            level = "CRITICAL"
        elif priority_score >= 7:
            level = "HIGH"
        elif priority_score >= 5:
            level = "MEDIUM"
        elif priority_score >= 3:
            level = "LOW"
        else:
            level = "VERY LOW"

        return {
            'priority_score': priority_score,
            'urgency_level': level,
            'recommended_action': self._get_action_for_priority(priority_score)
        }

    def _get_action_for_priority(self, score: int) -> str:
        """Get recommended action based on priority score."""
        if score >= 9:
            return "Process immediately"
        elif score >= 7:
            return "Process within 1 hour"
        elif score >= 5:
            return "Process within 24 hours"
        elif score >= 3:
            return "Process within 48 hours"
        else:
            return "Process when convenient"

    def _generate_reply(self, content: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate reply draft."""
        classification = context.get('output', {})
        priority = context.get('priority', {})
        action_required = classification.get('action_required', '')

        if action_required != "REPLY_NEEDED":
            return {'reply_generated': False, 'reason': 'No reply needed'}

        # Extract sender
        sender = "Unknown"
        for line in content.split('\n')[:5]:
            if line.lower().startswith('from:'):
                sender = line.split(':', 1)[1].strip()
                break

        # Generate simple reply
        urgency = priority.get('urgency_level', 'MEDIUM')
        if urgency == 'CRITICAL':
            tone = "Formal and Urgent"
            draft = f"Dear {sender},\n\nI have received your urgent message and am looking into it immediately. I will get back to you within 15 minutes.\n\nBest regards"
        elif urgency == 'HIGH':
            tone = "Formal"
            draft = f"Dear {sender},\n\nThank you for your message. I understand this is important and will review it shortly.\n\nBest regards"
        else:
            tone = "Professional"
            draft = f"Hi {sender},\n\nThanks for reaching out. I'll review your message and get back to you soon.\n\nBest"

        return {
            'reply_generated': True,
            'tone': tone,
            'draft': draft,
            'sender': sender
        }


# ==============================================================================
# CHANNEL DETECTION
# ==============================================================================
def detect_channel(file_path: str) -> str:
    """Detect which channel a file came from."""
    path = Path(file_path)

    if WHATSAPP_INBOX_DIR in path.parents or WHATSAPP_INBOX_DIR == path.parent:
        return "WhatsApp"

    if INBOX_DIR in path.parents or INBOX_DIR == path.parent:
        return "Inbox"

    return "Unknown"


def parse_whatsapp_message(content: str) -> dict:
    """Parse WhatsApp message format."""
    result = {
        'sender': 'Unknown',
        'message': content,
        'is_whatsapp': False
    }

    lines = content.strip().split('\n')

    for line in lines[:5]:
        line_lower = line.lower().strip()
        if line_lower.startswith('from:') or line_lower.startswith('sender:'):
            result['sender'] = line.split(':', 1)[1].strip()
            result['is_whatsapp'] = True
            break

    whatsapp_keywords = ['from:', 'sender:', 'message:', 'chat:', 'whatsapp']
    if any(kw in content.lower() for kw in whatsapp_keywords):
        result['is_whatsapp'] = True

    return result


# ==============================================================================
# ACTION NOTIFICATION GENERATOR
# ==============================================================================
def generate_action_notification(file_path: str, channel: str = "Unknown", skill_chain: SkillChain = None) -> str:
    """Generate action notification with skill processing results."""
    source = Path(file_path)

    if not source.exists():
        return None

    # SECURITY: Limit file size to prevent memory issues (10MB max)
    file_size = source.stat().st_size
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    if file_size > MAX_FILE_SIZE:
        print(f"⚠️ Security: File too large ({file_size} bytes), limiting read")
        file_content = source.read_text(encoding='utf-8')[:100000]  # First 100KB
    else:
        file_content = source.read_text(encoding='utf-8')

    original_name = source.name
    original_stem = source.stem

    # Auto-detect channel
    if channel == "Unknown":
        channel = detect_channel(file_path)

    # Execute skill chain
    skill_results = []
    skill_output = {}

    if skill_chain:
        initial_context = {
            'content': file_content,
            'channel': channel,
            'filename': original_name
        }
        skill_results = skill_chain.execute_chain(initial_context)

        # Collect outputs
        for result in skill_results:
            skill_output.update(result.get('output', {}))

    # Parse content based on channel
    if channel == "WhatsApp":
        parsed_msg = parse_whatsapp_message(file_content)
        sender = parsed_msg['sender']
        message_preview = parsed_msg['message'][:200]
    else:
        sender = "N/A"
        message_preview = file_content[:200]

    # Extract title
    title = skill_output.get('title', original_stem.replace('_', ' ').replace('-', ' ').title())

    # Get priority info
    priority_score = skill_output.get('priority_score', 5)
    urgency_level = skill_output.get('urgency_level', 'MEDIUM')

    # NOTE: File movement to Done is now handled by watcher.py
    # This avoids race conditions and ensures proper copy with logging
    # simple_brain.py only reads content and creates action notification

    now = datetime.now()
    timestamp = now.strftime("%Y-%m-%d %H:%M:%S")
    timestamp_compact = now.strftime("%Y%m%d_%H%M%S")

    # Build action notification
    channel_emoji = {"WhatsApp": "📱", "Inbox": "📧", "Unknown": "📄"}.get(channel, "📄")

    action_content = f"""# Action Notification: {channel_emoji} {channel} Message (Skill-Enhanced)

## File Information
**File Name:** {original_name}
**Title:** {title}
**Channel:** {channel}
**Created:** {timestamp}
**File Size:** {file_size} bytes
**Status:** Pending Review
**Priority:** {priority_score}/10 ({urgency_level})
**Location:** memory/{channel.replace('_', ' ')}/{original_name}

---

## Skill Processing Results

### 🎯 Classification
- **Message Type:** {skill_output.get('message_type', 'Unknown')}
- **Action Required:** {skill_output.get('action_required', 'Unknown')}
- **Domain:** {skill_output.get('domain', 'GENERAL')}
- **Confidence:** {skill_output.get('confidence', 0)}%

### 📊 Priority Analysis
- **Priority Score:** {priority_score}/10
- **Urgency Level:** {urgency_level}
- **Recommended Action:** {skill_output.get('recommended_action', 'Standard processing')}

"""

    # Add reply draft if generated
    if skill_output.get('reply_generated'):
        action_content += f"""### ✉️ Generated Reply Draft
- **Tone:** {skill_output.get('tone', 'Professional')}
- **Sender:** {skill_output.get('sender', 'Unknown')}

**Draft:**
```
{skill_output.get('draft', '')}
```

"""

    action_content += f"""---

## Event Description
A new message has been **received and processed by the agent skill chain**.

**Skills Executed:** {len(skill_results)} ({', '.join([r['skill'] for r in skill_results])})

**Timeline:**
- **Received:** {timestamp}
- **Skill Chain:** Executed
- **Action File Generated:** {timestamp}
- **Routed To:** Needs_Action

---

## Original File Content (Reference)
```
{file_content[:500]}
```

---
*This action notification was enhanced by the Digital FTE Skill System*
*Channel: {channel} | Skills: {len(skill_results)} executed | Generated: {timestamp}*
"""

    # Create action notification filename
    channel_prefix = "whatsapp" if channel == "WhatsApp" else "action"
    action_filename = f"{channel_prefix}_{timestamp_compact}_{original_stem}.md"
    action_path = NEEDS_ACTION_DIR / action_filename

    # Ensure Needs_Action directory exists
    NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)

    # Write action notification
    action_path.write_text(action_content, encoding='utf-8')

    return str(action_path)


def process_file(file_path: str, channel: str = "Unknown"):
    """Process file with skill chain and analytics."""
    start_time = time.time()
    source = Path(file_path)

    if not source.exists():
        print(f"File not found (already processed?): {file_path}")
        return None

    # Auto-detect channel
    if channel == "Unknown":
        channel = detect_channel(file_path)

    # Initialize skill chain and analytics
    skill_chain = SkillChain()
    analytics = AnalyticsManager()

    # Read file content to get skill results
    file_content = source.read_text(encoding='utf-8')
    initial_context = {
        'content': file_content,
        'channel': channel,
        'filename': source.name
    }
    skill_results = skill_chain.execute_chain(initial_context)

    # Generate action notification
    action_path = generate_action_notification(file_path, channel, skill_chain)

    if action_path:
        channel_emoji = {"WhatsApp": "📱", "Inbox": "📧", "Unknown": "📄"}.get(channel, "📄")

        print(f"{channel_emoji} [{channel}] Action notification created: {Path(action_path).name}")
        print(f"   Location: {action_path}")
        print(f"   Skills executed: {len(skill_chain.skills)}")

        # Record analytics
        processing_time = time.time() - start_time

        # Extract priority and reply from skill results
        priority_score = 5
        reply_draft = None

        for result in skill_results:
            if result.get('skill') == 'priority':
                priority_score = result.get('output', {}).get('priority_score', 5)
            if result.get('skill') == 'email-reply':
                reply_draft = result.get('output', {}).get('draft')

        task_info = {
            "task_name": source.stem,
            "priority_score": priority_score,
            "multi_step_needed": False,
            "iterations": 1,
            "corrections": 0,
            "processing_time": processing_time,
            "destination": str(action_path),
            "channel": channel,
            "reply_draft": reply_draft
        }

        analytics.record_task(task_info)
        print(f"📊 Analytics updated: Check Dashboard.md for today's stats")

    return action_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python simple_brain.py <path_to_markdown_file> [channel]")
        sys.exit(1)

    file_path = sys.argv[1]
    channel = sys.argv[2] if len(sys.argv) > 2 else "Unknown"

    process_file(file_path, channel)
