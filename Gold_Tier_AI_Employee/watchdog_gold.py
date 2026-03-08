#!/usr/bin/env python3
"""
Watchdog Gold – Gold Tier System Monitor

Monitors critical system components and restarts them if they fail:
- Ollama server (http://localhost:11434)
- Watchers (filesystem, Gmail, approval)
- MCP servers (email, LinkedIn, Odoo)
- Main orchestrator
- Ralph Loop processes

Runs as background daemon/cron job every 5 minutes.
"""

import os
import sys
import json
import time
import subprocess
import signal
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from multiprocessing import Process, Queue
import threading

# Load environment variables
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / '.env'
    load_dotenv(env_path)
except ImportError:
    pass

from logging_middleware import log_action


class WatchdogGold:
    """
    Gold Tier system watchdog - monitors and restarts components.

    Features:
    - Ollama server health checks
    - Watcher process monitoring
    - MCP server availability checks
    - Automatic restart on failure
    - Alert notifications
    - Status dashboard updates
    """

    # Component configurations
    OLLAMA_URL = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
    OLLAMA_START_COMMAND = os.getenv('OLLAMA_START_COMMAND', 'ollama serve')

    CHECK_INTERVAL = int(os.getenv('WATCHDOG_CHECK_INTERVAL', '300'))  # 5 minutes default
    MAX_RESTART_ATTEMPTS = 3
    RESTART_DELAY = 10  # seconds between restart attempts

    # Component status tracking
    component_status: Dict[str, Dict[str, Any]] = {}

    def __init__(self):
        """Initialize Watchdog Gold."""
        self.running = False
        self.restart_counts: Dict[str, int] = {}
        self.last_check_time = None
        self.alert_queue = Queue()

        # Initialize component status
        self._initialize_components()

        # Set up signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _initialize_components(self):
        """Initialize component tracking."""
        self.component_status = {
            'ollama': {
                'name': 'Ollama Server',
                'type': 'external_service',
                'url': self.OLLAMA_URL,
                'enabled': True,
                'required': True,
                'last_check': None,
                'status': 'unknown',
                'restart_command': self.OLLAMA_START_COMMAND
            },
            'watcher_filesystem': {
                'name': 'Filesystem Watcher',
                'type': 'internal_process',
                'enabled': os.getenv('FILESYSTEM_ENABLED', 'true').lower() == 'true',
                'required': False,
                'last_check': None,
                'status': 'unknown'
            },
            'watcher_gmail': {
                'name': 'Gmail Watcher',
                'type': 'internal_process',
                'enabled': os.getenv('GMAIL_ENABLED', 'false').lower() == 'true',
                'required': False,
                'last_check': None,
                'status': 'unknown'
            },
            'main_orchestrator': {
                'name': 'Main Orchestrator',
                'type': 'internal_process',
                'enabled': True,
                'required': True,
                'last_check': None,
                'status': 'unknown'
            },
            'approval_executor': {
                'name': 'Approval Executor',
                'type': 'internal_process',
                'enabled': True,
                'required': True,
                'last_check': None,
                'status': 'unknown'
            },
            'mcp_email': {
                'name': 'Email MCP Server',
                'type': 'mcp_server',
                'enabled': True,
                'required': False,
                'last_check': None,
                'status': 'unknown'
            },
            'mcp_linkedin': {
                'name': 'LinkedIn MCP Server',
                'type': 'mcp_server',
                'enabled': True,
                'required': False,
                'last_check': None,
                'status': 'unknown'
            },
            'mcp_odoo': {
                'name': 'Odoo MCP Server',
                'type': 'mcp_server',
                'enabled': True,
                'required': False,
                'last_check': None,
                'status': 'unknown'
            }
        }

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        print(f"\n🛑 Watchdog Gold shutting down (signal {signum})...")
        self.running = False

    def log(self, message: str):
        """Log message with timestamp."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [WATCHDOG-GOLD] {message}")

    def check_ollama_health(self) -> Tuple[bool, str]:
        """
        Check if Ollama server is running and responsive.

        Returns:
            Tuple of (healthy: bool, message: str)
        """
        try:
            import requests

            # Try to fetch models
            response = requests.get(
                f"{self.OLLAMA_URL}/api/tags",
                timeout=5
            )
            response.raise_for_status()

            data = response.json()
            model_count = len(data.get('models', []))

            return True, f"Healthy ({model_count} models available)"

        except requests.ConnectionError:
            return False, "Connection refused - Ollama not running"
        except requests.Timeout:
            return False, "Connection timeout - Ollama not responding"
        except Exception as e:
            return False, f"Health check failed: {e}"

    def restart_ollama(self) -> bool:
        """
        Restart Ollama server.

        Returns:
            True if restart successful
        """
        self.log("🔄 Attempting to restart Ollama...")

        try:
            # Kill existing ollama processes
            subprocess.run(
                ['pkill', '-f', 'ollama'],
                capture_output=True,
                timeout=5
            )

            time.sleep(2)

            # Start ollama
            process = subprocess.Popen(
                self.OLLAMA_START_COMMAND.split(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True
            )

            # Wait a bit for startup
            time.sleep(5)

            # Check if it started
            healthy, _ = self.check_ollama_health()

            if healthy:
                self.log("✅ Ollama restarted successfully")
                log_action(
                    "watchdog_restart",
                    {"component": "ollama", "success": True}
                )
                return True
            else:
                self.log("❌ Ollama restart failed - still not responding")
                return False

        except Exception as e:
            self.log(f"❌ Failed to restart Ollama: {e}")
            log_action(
                "watchdog_restart",
                {"component": "ollama", "success": False, "error": str(e)}
            )
            return False

    def check_process(self, process_name: str) -> Tuple[bool, str]:
        """
        Check if a process is running.

        Args:
            process_name: Name of the process to check

        Returns:
            Tuple of (running: bool, message: str)
        """
        try:
            result = subprocess.run(
                ['pgrep', '-f', process_name],
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                # Process is running
                pids = result.stdout.strip().split('\n')
                return True, f"Running ({len(pids)} process(es))"

            return False, "Not running"

        except Exception as e:
            return False, f"Check failed: {e}"

    def restart_component(self, component_key: str) -> bool:
        """
        Restart a component.

        Args:
            component_key: Key of component in component_status

        Returns:
            True if restart successful
        """
        component = self.component_status[component_key]

        if component['type'] == 'external_service':
            # Handled separately (e.g., Ollama)
            return False

        self.log(f"🔄 Attempting to restart {component['name']}...")

        # Implementation depends on component
        # This is a skeleton - restart logic would go here

        log_action(
            "watchdog_restart",
            {"component": component_key, "success": False, "skeleton": True}
        )

        return False  # Skeleton - not implemented

    def check_all_components(self) -> Dict[str, Any]:
        """
        Check health of all components.

        Returns:
            Summary dictionary with overall status
        """
        self.last_check_time = datetime.now()

        summary = {
            'timestamp': self.last_check_time.isoformat(),
            'components': {},
            'overall_status': 'healthy',
            'issues': [],
            'required_down': 0
        }

        for key, component in self.component_status.items():
            if not component['enabled']:
                continue

            status = 'unknown'
            message = ''

            if component['type'] == 'external_service':
                if key == 'ollama':
                    healthy, msg = self.check_ollama_health()
                    status = 'healthy' if healthy else 'unhealthy'
                    message = msg

            elif component['type'] == 'internal_process':
                # Check if process is running
                running, msg = self.check_process(component['name'].lower().replace(' ', '_'))
                status = 'running' if running else 'stopped'
                message = msg

            elif component['type'] == 'mcp_server':
                # Check MCP server health
                # This would call health_check() on the MCP server
                # For skeleton, just report status
                status = 'unknown'
                message = 'Health check not implemented (skeleton)'

            # Update component status
            component['last_check'] = self.last_check_time.isoformat()
            component['status'] = status

            summary['components'][key] = {
                'name': component['name'],
                'status': status,
                'message': message
            }

            # Track issues
            if status in ['unhealthy', 'stopped', 'unknown']:
                if component['required']:
                    summary['required_down'] += 1
                summary['issues'].append(f"{component['name']}: {message}")

        # Set overall status
        if summary['required_down'] > 0:
            summary['overall_status'] = 'critical'
        elif len(summary['issues']) > 0:
            summary['overall_status'] = 'degraded'

        return summary

    def run_watchdog_cycle(self) -> Dict[str, Any]:
        """
        Run one watchdog cycle (check all components).

        Returns:
            Summary dictionary
        """
        self.log("🔍 Running watchdog cycle...")

        summary = self.check_all_components()

        # Log summary
        self.log(f"Overall Status: {summary['overall_status'].upper()}")
        self.log(f"Issues Found: {len(summary['issues'])}")

        if summary['issues']:
            for issue in summary['issues']:
                self.log(f"  ⚠️  {issue}")

        # Take action on critical failures
        if summary['overall_status'] == 'critical':
            self.log("🚨 CRITICAL: Required components down!")

            # Try to restart critical components
            for key, component_info in summary['components'].items():
                if (component_info['status'] in ['unhealthy', 'stopped'] and
                    self.component_status[key]['required']):

                    self.log(f"🔄 Attempting restart: {key}")

                    if key == 'ollama':
                        restart_success = self.restart_ollama()
                        if restart_success:
                            summary['components'][key]['status'] = 'restarted'

        # Log to file
        log_action(
            "watchdog_cycle",
            summary
        )

        # Update dashboard
        self._update_dashboard(summary)

        return summary

    def _update_dashboard(self, summary: Dict[str, Any]):
        """
        Update the Dashboard.md with current system status.

        Args:
            summary: Watchdog summary dictionary
        """
        try:
            dashboard_path = Path('memory/Dashboard.md')

            if not dashboard_path.exists():
                return

            # Read current dashboard
            content = dashboard_path.read_text(encoding='utf-8')

            # Find or create system status section
            if '## System Status' in content:
                # Update existing section
                import re

                status_section = f"""## System Status

**Last Check:** {summary['timestamp']}
**Overall Status:** {summary['overall_status'].upper()}

### Component Health

| Component | Status | Notes |
|-----------|--------|-------|
"""
                for key, comp in summary['components'].items():
                    status_section += f"| {comp['name']} | {comp['status'].upper()} | {comp['message']} |\n"

                status_section += f"""

### Watchdog Alerts

{'**All systems operational**' if len(summary['issues']) == 0 else '**Issues detected:** ' + ', '.join(summary['issues'])}

---

**Watchdog Gold v1.0** | **Last Updated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

                # Replace section
                content = re.sub(
                    r'## System Status.*?(?=\n\n##|\Z)',
                    status_section,
                    content,
                    flags=re.DOTALL
                )
            else:
                # Append new section
                status_section = f"""

---

## System Status

**Last Check:** {summary['timestamp']}
**Overall Status:** {summary['overall_status'].upper()}

### Component Health

| Component | Status | Notes |
|-----------|--------|-------|
"""
                for key, comp in summary['components'].items():
                    status_section += f"| {comp['name']} | {comp['status'].upper()} | {comp['message']} |\n"

                status_section += f"""

### Watchdog Alerts

{'**All systems operational**' if len(summary['issues']) == 0 else '**Issues detected:** ' + ', '.join(summary['issues'])}

---

**Watchdog Gold v1.0** | **Last Updated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
                content += status_section

            # Write updated dashboard
            dashboard_path.write_text(content, encoding='utf-8')

            self.log("✅ Dashboard updated")

        except Exception as e:
            self.log(f"⚠️  Failed to update dashboard: {e}")

    def start(self):
        """Start the watchdog in a loop."""
        self.running = True
        self.log("▶️  Watchdog Gold starting...")

        self.log(f"   Check interval: {self.CHECK_INTERVAL}s ({self.CHECK_INTERVAL//60} minutes)")
        self.log(f"   Components monitored: {len(self.component_status)}")

        try:
            cycle_count = 0
            while self.running:
                cycle_count += 1

                self.log(f"🔄 Cycle #{cycle_count}")

                # Run watchdog cycle
                summary = self.run_watchdog_cycle()

                # Wait for next cycle
                if self.running:
                    self.log(f"💤 Waiting {self.CHECK_INTERVAL}s until next check...")
                    time.sleep(self.CHECK_INTERVAL)

        except KeyboardInterrupt:
            self.log("🛑 Watchdog Gold stopped by user")
        finally:
            self.log("📊 Final status:")
            final_summary = self.check_all_components()
            for key, comp in final_summary['components'].items():
                self.log(f"  {comp['name']}: {comp['status']}")


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def start_watchdog():
    """Start Watchdog Gold daemon."""
    watchdog = WatchdogGold()
    watchdog.start()


def run_single_cycle():
    """Run a single watchdog cycle (for cron)."""
    watchdog = WatchdogGold()
    summary = watchdog.run_watchdog_cycle()
    return summary


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Watchdog Gold - System Monitor")
    parser.add_argument("--once", action="store_true",
                       help="Run single check cycle (for cron)")
    parser.add_argument("--interval", type=int, default=300,
                       help="Check interval in seconds (default: 300)")
    args = parser.parse_args()

    if args.once:
        print("Running single watchdog cycle...")
        summary = run_single_cycle()
        print(f"\nStatus: {summary['overall_status']}")
        print(f"Issues: {len(summary['issues'])}")
    else:
        print("Starting Watchdog Gold daemon...")
        start_watchdog()
