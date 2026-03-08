#!/usr/bin/env python3
"""
Audit Orchestrator – Gold Tier Weekly Briefing Generator

Generates weekly CEO briefings by analyzing:
- Completed tasks in /Done/ (last 7 days)
- Business goals progress from Business_Goals.md
- Performance metrics from analytics.json
- Action logs from /Logs/
- Bottlenecks and patterns
- Suggestions for improvement

Runs via cron: Sunday 23:00 (or schedule via orchestrator/scheduler.py)

Output: memory/Briefings/YYYY-Www-CEO-Briefing.md
"""

import os
import sys
import json
import re
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from collections import defaultdict, Counter

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent))

try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / '.env'
    load_dotenv(env_path)
except ImportError:
    pass

from ollama_client import OllamaClient, get_ollama_client
from logging_middleware import log_action, get_logging_middleware


class AuditOrchestrator:
    """
    Weekly briefing generator using Ollama for analysis.

    Analyzes past week's activity and generates comprehensive CEO briefing.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize audit orchestrator.

        Args:
            config: Optional configuration
        """
        # Paths
        self.base_dir = Path(__file__).parent
        self.memory_dir = self.base_dir / 'memory'
        self.briefings_dir = self.memory_dir / 'Briefings'
        self.done_dir = self.memory_dir / 'Done'
        self.logs_dir = self.memory_dir / 'Logs'
        self.vault_logs_dir = self.memory_dir / 'Vault' / 'Logs'
        self.analytics_file = self.memory_dir / 'analytics.json'
        self.business_goals_file = self.memory_dir / 'Business_Goals.md'
        self.dashboard_file = self.memory_dir / 'Dashboard.md'

        # Ensure directories exist
        self.briefings_dir.mkdir(parents=True, exist_ok=True)

        # Initialize Ollama client
        self.ollama = get_ollama_client()
        self.logger = get_logging_middleware()

        # Configuration
        self.briefing_day = os.getenv('BRIEFING_DAY', 'sunday').lower()
        self.briefing_time = os.getenv('BRIEFING_TIME', '23:00')

    def _get_week_range(self) -> tuple[datetime, datetime]:
        """
        Get date range for current week (Monday to Sunday).

        Returns:
            Tuple of (week_start, week_end)
        """
        today = datetime.now()
        # Find Monday of this week
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)

        # Set times
        week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
        week_end = week_end.replace(hour=23, minute=59, second=59, microsecond=999999)

        return week_start, week_end

    def _get_last_7_days(self) -> tuple[datetime, datetime]:
        """
        Get date range for last 7 days.

        Returns:
            Tuple of (start_date, end_date)
        """
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)
        return start_date, end_date

    def _read_business_goals(self) -> Dict[str, Any]:
        """
        Read Business_Goals.md and extract key metrics.

        Returns:
            Dictionary with business goals
        """
        goals = {
            "revenue_target": 0,
            "current_revenue": 0,
            "growth_target": 0,
            "daily_task_target": 100,
            "human_intervention_target": 20,
            "rate_limits": {},
            "subscription_blacklist": []
        }

        if not self.business_goals_file.exists():
            return goals

        try:
            content = self.business_goals_file.read_text(encoding='utf-8')

            # Parse revenue targets
            revenue_match = re.search(r'\*\*Monthly Revenue Target:\*\*\s*\$?([\d,]+)', content)
            if revenue_match:
                goals["revenue_target"] = int(revenue_match.group(1).replace(',', ''))

            current_match = re.search(r'\*\*Current Monthly Revenue:\*\*\s*\$?([\d,]+)', content)
            if current_match:
                goals["current_revenue"] = int(current_match.group(1).replace(',', ''))

            growth_match = re.search(r'\*\*Growth Target:\*\*\s*\+?(\d+)%', content)
            if growth_match:
                goals["growth_target"] = int(growth_match.group(1))

            # Parse task targets
            task_match = re.search(r'Process\s+(\d+)\+\s*tasks per day', content)
            if task_match:
                goals["daily_task_target"] = int(task_match.group(1))

            # Parse rate limits
            email_limit = re.search(r'\*\*Emails:\*\*\s*(\d+)\s*emails/day', content)
            if email_limit:
                goals["rate_limits"]["emails_per_day"] = int(email_limit.group(1))

            payment_limit = re.search(r'\*\*Payments:\*\*\s*(\d+)\s*payments/hour', content)
            if payment_limit:
                goals["rate_limits"]["payments_per_hour"] = int(payment_limit.group(1))

            social_limit = re.search(r'\*\*Social posts:\*\*\s*(\d+)\s*posts/day', content)
            if social_limit:
                goals["rate_limits"]["social_posts_per_day"] = int(social_limit.group(1))

        except Exception as e:
            log_action(
                "briefing_error",
                {"error": f"Failed to read Business_Goals.md: {e}"},
                result="failure"
            )

        return goals

    def _read_analytics(self) -> Dict[str, Any]:
        """
        Read analytics.json for performance metrics.

        Returns:
            Analytics data dictionary
        """
        if not self.analytics_file.exists():
            return {}

        try:
            content = self.analytics_file.read_text(encoding='utf-8')
            return json.loads(content)
        except Exception as e:
            log_action(
                "briefing_error",
                {"error": f"Failed to read analytics.json: {e}"},
                result="failure"
            )
            return {}

    def _scan_done_folder(self, start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
        """
        Scan /Done/ folder for completed tasks in date range.

        Args:
            start_date: Start of date range
            end_date: End of date range

        Returns:
            List of completed task info
        """
        completed_tasks = []

        if not self.done_dir.exists():
            return completed_tasks

        try:
            for file_path in self.done_dir.iterdir():
                if file_path.is_file():
                    # Try to extract date from filename
                    # Format: YYYYMMDD_HHMMSS_name.ext
                    match = re.match(r'(\d{8})_(\d{6})', file_path.name)
                    if match:
                        try:
                            file_date = datetime.strptime(match.group(1), '%Y%m%d')

                            if start_date <= file_date <= end_date:
                                completed_tasks.append({
                                    "filename": file_path.name,
                                    "date": file_date.isoformat(),
                                    "size": file_path.stat().st_size
                                })
                        except ValueError:
                            continue

        except Exception as e:
            log_action(
                "briefing_error",
                {"error": f"Failed to scan Done folder: {e}"},
                result="failure"
            )

        return completed_tasks

    def _read_action_logs(self, start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
        """
        Read action logs from /Logs/ for date range.

        Args:
            start_date: Start of date range
            end_date: End of date range

        Returns:
            List of log entries
        """
        log_entries = []

        if not self.logs_dir.exists():
            return log_entries

        try:
            # Read each day's log file
            current_date = start_date.date()
            while current_date <= end_date.date():
                log_file = self.logs_dir / f"{current_date.strftime('%Y-%m-%d')}.json"

                if log_file.exists():
                    with open(log_file, 'r', encoding='utf-8') as f:
                        for line in f:
                            try:
                                entry = json.loads(line.strip())
                                log_entries.append(entry)
                            except json.JSONDecodeError:
                                continue

                current_date += timedelta(days=1)

        except Exception as e:
            log_action(
                "briefing_error",
                {"error": f"Failed to read action logs: {e}"},
                result="failure"
            )

        return log_entries

    def _analyze_action_logs(self, log_entries: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze action logs and extract metrics.

        Args:
            log_entries: List of log entries

        Returns:
            Analysis results
        """
        analysis = {
            "total_actions": len(log_entries),
            "by_type": defaultdict(int),
            "by_result": defaultdict(int),
            "errors": [],
            "slow_actions": [],
            "ollama_calls": 0,
            "mcp_actions": 0,
            "hitl_approvals": 0
        }

        for entry in log_entries:
            # Count by type
            action_type = entry.get("action_type", "unknown")
            analysis["by_type"][action_type] += 1

            # Count by result
            result = entry.get("result", "unknown")
            analysis["by_result"][result] += 1

            # Track errors
            if result == "failure" and "error" in entry:
                analysis["errors"].append({
                    "type": action_type,
                    "error": entry["error"],
                    "timestamp": entry.get("timestamp")
                })

            # Track slow actions (>10 seconds)
            duration = entry.get("duration_seconds", 0)
            if duration > 10:
                analysis["slow_actions"].append({
                    "type": action_type,
                    "duration": duration,
                    "timestamp": entry.get("timestamp")
                })

            # Count specific types
            if action_type == "ollama_call":
                analysis["ollama_calls"] += 1
            elif action_type.startswith("mcp_"):
                analysis["mcp_actions"] += 1
            elif action_type == "hitl_approval":
                analysis["hitl_approvals"] += 1

        return analysis

    def _generate_briefing_with_ollama(
        self,
        week_start: datetime,
        week_end: datetime,
        business_goals: Dict[str, Any],
        analytics: Dict[str, Any],
        completed_tasks: List[Dict[str, Any]],
        log_analysis: Dict[str, Any]
    ) -> str:
        """
        Use Ollama to generate comprehensive briefing.

        Args:
            week_start: Week start date
            week_end: Week end date
            business_goals: Business goals data
            analytics: Analytics data
            completed_tasks: Completed tasks list
            log_analysis: Log analysis results

        Returns:
            Generated briefing markdown
        """
        # Build context for Ollama
        context = {
            "week_range": f"{week_start.strftime('%Y-%m-%d')} to {week_end.strftime('%Y-%m-%d')}",
            "business_goals": business_goals,
            "completed_tasks_count": len(completed_tasks),
            "total_actions": log_analysis.get("total_actions", 0),
            "ollama_calls": log_analysis.get("ollama_calls", 0),
            "mcp_actions": log_analysis.get("mcp_actions", 0),
            "hitl_approvals": log_analysis.get("hitl_approvals", 0),
            "errors_count": len(log_analysis.get("errors", [])),
            "slow_actions_count": len(log_analysis.get("slow_actions", [])),
            "success_rate": (
                log_analysis["by_result"].get("success", 0) / log_analysis["total_actions"] * 100
                if log_analysis["total_actions"] > 0 else 0
            )
        }

        # Build system prompt
        system_prompt = """You are an executive AI assistant generating a weekly CEO briefing for an autonomous AI employee system.

Your briefing should be:
- Professional and concise
- Data-driven with specific metrics
- Actionable with clear recommendations
- Honest about challenges and failures
- Forward-looking with improvement suggestions

Format your response as a markdown document with these sections:
# Executive Summary
# Performance Metrics
# Business Goals Progress
# Activity Highlights
# Bottlenecks & Issues
# Recommendations
# Next Week's Focus

Be specific with numbers and dates. Use tables where appropriate."""

        # Build user prompt
        user_prompt = f"""Generate a weekly CEO briefing for the period {context['week_range']}.
Here's the data to analyze:
"""

        # Add business goals context
        user_prompt += f"""
Business Goals:
- Revenue Target: ${context['business_goals'].get('revenue_target', 0):,.0f}/month
- Current Revenue: ${context['business_goals'].get('current_revenue', 0):,.0f}/month
- Growth Target: +{context['business_goals'].get('growth_target', 0)}%
- Daily Task Target: {context['business_goals'].get('daily_task_target', 100)} tasks/day
"""

        # Add performance metrics
        user_prompt += f"""
Performance This Week:
- Completed Tasks: {context['completed_tasks_count']}
- Total Actions: {context['total_actions']}
- Ollama AI Calls: {context['ollama_calls']}
- MCP Server Actions: {context['mcp_actions']}
- HITL Approvals: {context['hitl_approvals']}
- Success Rate: {context['success_rate']:.1f}%
- Errors: {context['errors_count']}
- Slow Actions (>10s): {context['slow_actions_count']}
"""

        # Add detailed breakdown
        if log_analysis.get("by_type"):
            user_prompt += "\nAction Breakdown:\n"
            for action_type, count in sorted(log_analysis["by_type"].items(), key=lambda x: x[1], reverse=True):
                user_prompt += f"- {action_type}: {count}\n"

        # Add errors if any
        if log_analysis.get("errors"):
            user_prompt += "\nKey Errors:\n"
            for error in log_analysis["errors"][:5]:  # Top 5
                user_prompt += f"- {error['type']}: {error['error']}\n"

        # Call Ollama
        try:
            response = self.ollama.call_ollama_simple(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=0.7
            )

            return response

        except Exception as e:
            # Fallback to basic briefing if Ollama fails
            return self._generate_fallback_briefing(context, log_analysis)

    def _generate_fallback_briefing(
        self,
        context: Dict[str, Any],
        log_analysis: Dict[str, Any]
    ) -> str:
        """Generate basic briefing without Ollama."""
        briefing = f"""# Weekly CEO Briefing - {context['week_range']}

*Generated automatically by Digital FTE Gold Tier*

---

## Executive Summary

This week, the autonomous AI employee processed **{context['completed_tasks_count']} tasks** with a **{context['success_rate']:.1f}% success rate**.

---

## Performance Metrics

| Metric | Value |
|--------|-------|
| **Completed Tasks** | {context['completed_tasks_count']} |
| **Total Actions** | {context['total_actions']} |
| **AI Calls (Ollama)** | {context['ollama_calls']} |
| **MCP Actions** | {context['mcp_actions']} |
| **HITL Approvals** | {context['hitl_approvals']} |
| **Success Rate** | {context['success_rate']:.1f}% |
| **Errors** | {context['errors_count']} |
| **Slow Actions** | {context['slow_actions_count']} |

---

## Business Goals Progress

- **Revenue Target:** ${context['business_goals'].get('revenue_target', 0):,.0f}/month
- **Current Revenue:** ${context['business_goals'].get('current_revenue', 0):,.0f}/month
- **Growth Target:** +{context['business_goals'].get('growth_target', 0)}%
- **Daily Task Target:** {context['business_goals'].get('daily_task_target', 100)} tasks/day

---

## Activity Highlights

*Generated without Ollama - detailed highlights unavailable*

---

## Bottlenecks & Issues

- **Errors:** {context['errors_count']}
- **Slow Actions:** {context['slow_actions_count']}

---

## Recommendations

1. Review {context['errors_count']} error(s) from this week
2. Optimize {context['slow_actions_count']} slow action(s)
3. Continue monitoring success rate

---

## Next Week's Focus

- Maintain success rate above 95%
- Reduce slow actions
- Improve error handling

---

*Briefing Generated: {datetime.now().isoformat()}*
*Digital FTE Gold Tier*
"""
        return briefing

    def generate_briefing(self, force: bool = False) -> Optional[str]:
        """
        Generate weekly CEO briefing.

        Args:
            force: Force generation even if not scheduled day

        Returns:
            Path to generated briefing file, or None if failed
        """
        start_time = datetime.now()
        log_action("briefing_start", {"force": force})

        try:
            # Check if today is briefing day (unless forced)
            today = datetime.now().strftime("%A").lower()
            if not force and today != self.briefing_day:
                log_action(
                    "briefing_skipped",
                    {"reason": f"Not briefing day (today: {today}, scheduled: {self.briefing_day})"}
                )
                return None

            # Get date range (last 7 days)
            start_date, end_date = self._get_last_7_days()

            # Collect data
            business_goals = self._read_business_goals()
            analytics = self._read_analytics()
            completed_tasks = self._scan_done_folder(start_date, end_date)
            log_entries = self._read_action_logs(start_date, end_date)
            log_analysis = self._analyze_action_logs(log_entries)

            # Generate briefing with Ollama
            briefing_content = self._generate_briefing_with_ollama(
                start_date, end_date,
                business_goals, analytics,
                completed_tasks, log_analysis
            )

            # Generate filename
            week_number = start_date.isocalendar()[1]
            year = start_date.year
            filename = f"{year}-W{week_number:02d}-CEO-Briefing.md"
            briefing_path = self.briefings_dir / filename

            # Write briefing
            briefing_path.write_text(briefing_content, encoding='utf-8')

            duration = (datetime.now() - start_time).total_seconds()

            log_action(
                "briefing_complete",
                {
                    "filename": filename,
                    "week": f"{year}-W{week_number:02d}",
                    "tasks_analyzed": len(completed_tasks),
                    "actions_analyzed": len(log_entries)
                },
                duration_seconds=duration
            )

            return str(briefing_path)

        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            log_action(
                "briefing_error",
                {"error": str(e)},
                result="failure",
                duration_seconds=duration
            )
            return None


# Convenience functions
def generate_weekly_briefing(force: bool = False) -> Optional[str]:
    """Generate weekly CEO briefing."""
    orchestrator = AuditOrchestrator()
    return orchestrator.generate_briefing(force=force)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate weekly CEO briefing")
    parser.add_argument("--force", action="store_true", help="Force generation even if not scheduled day")
    args = parser.parse_args()

    print("Generating weekly CEO briefing...")
    briefing_path = generate_weekly_briefing(force=args.force)

    if briefing_path:
        print(f"✅ Briefing generated: {briefing_path}")
    else:
        print("⚠️ Briefing not generated (wrong day or error)")
