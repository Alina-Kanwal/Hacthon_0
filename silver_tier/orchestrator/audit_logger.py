#!/usr/bin/env python3
"""
Audit Logger – Silver Tier

Logs all action execution attempts to /Logs/YYYY-MM-DD.jsonl

Format: One JSON object per line (JSONL - JSON Lines)
Each log entry contains timestamp, action, status, and details.
"""

import os
import sys
import json
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional


class AuditLogger:
    """
    Audit logger for action execution.

    Logs all actions to daily JSONL files in /Logs/YYYY-MM-DD.jsonl

    Format per line:
    {
      "timestamp": "2026-03-03T12:34:56",
      "action_type": "EMAIL-SEND",
      "action_id": "EMAIL-SEND_20260303_123456_slug",
      "status": "SUCCESS" | "FAILURE" | "ATTEMPT",
      "duration_seconds": 1.234,
      "details": {...}
    }
    """

    def __init__(self, logs_dir: str = "memory/Logs"):
        """
        Initialize audit logger.

        Args:
            logs_dir: Directory for log files (default: memory/Logs)
        """
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    def _get_log_file_path(self) -> Path:
        """
        Get log file path for today.

        Returns:
            Path to today's log file (YYYY-MM-DD.jsonl)
        """
        today = datetime.now().strftime("%Y-%m-%d")
        return self.logs_dir / f"{today}.jsonl"

    def log(self, entry: Dict[str, Any]) -> None:
        """
        Write log entry to today's log file.

        Args:
            entry: Dictionary with log data
        """
        # Add timestamp if not present
        if 'timestamp' not in entry:
            entry['timestamp'] = datetime.now().isoformat()

        # Write to log file (append mode)
        log_file = self._get_log_file_path()

        try:
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(entry) + '\n')
        except Exception as e:
            print(f"⚠️ Failed to write audit log: {e}")

    def log_attempt(self, action_type: str, action_id: str, details: Dict[str, Any]) -> None:
        """
        Log action attempt.

        Args:
            action_type: Type of action (e.g., "EMAIL-SEND")
            action_id: Unique action ID
            details: Additional details
        """
        self.log({
            'level': 'INFO',
            'status': 'ATTEMPT',
            'action_type': action_type,
            'action_id': action_id,
            'details': details
        })

    def log_success(self, action_type: str, action_id: str, duration_seconds: float,
                    details: Dict[str, Any]) -> None:
        """
        Log successful action execution.

        Args:
            action_type: Type of action
            action_id: Unique action ID
            duration_seconds: Execution time
            details: Additional details
        """
        self.log({
            'level': 'INFO',
            'status': 'SUCCESS',
            'action_type': action_type,
            'action_id': action_id,
            'duration_seconds': round(duration_seconds, 3),
            'details': details
        })

    def log_failure(self, action_type: str, action_id: str, error: str,
                    details: Dict[str, Any]) -> None:
        """
        Log failed action execution.

        Args:
            action_type: Type of action
            action_id: Unique action ID
            error: Error message
            details: Additional details
        """
        self.log({
            'level': 'ERROR',
            'status': 'FAILURE',
            'action_type': action_type,
            'action_id': action_id,
            'error': error,
            'details': details
        })

    def log_approval(self, action_type: str, action_id: str, approver: str,
                    comments: Optional[str] = None) -> None:
        """
        Log approval action.

        Args:
            action_type: Type of action being approved
            action_id: Unique action ID
            approver: Who approved (e.g., "human" or name)
            comments: Optional approval comments
        """
        self.log({
            'level': 'INFO',
            'status': 'APPROVED',
            'action_type': action_type,
            'action_id': action_id,
            'approver': approver,
            'comments': comments
        })

    def log_rejection(self, action_type: str, action_id: str, rejecter: str,
                     reason: Optional[str] = None) -> None:
        """
        Log rejection action.

        Args:
            action_type: Type of action being rejected
            action_id: Unique action ID
            rejecter: Who rejected
            reason: Optional rejection reason
        """
        self.log({
            'level': 'INFO',
            'status': 'REJECTED',
            'action_type': action_type,
            'action_id': action_id,
            'rejecter': rejecter,
            'reason': reason
        })

    def get_todays_logs(self) -> list:
        """
        Read and return all of today's log entries.

        Returns:
            List of log entry dictionaries
        """
        log_file = self._get_log_file_path()

        if not log_file.exists():
            return []

        entries = []

        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            entry = json.loads(line)
                            entries.append(entry)
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            print(f"⚠️ Failed to read log file: {e}")

        return entries

    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics from today's logs.

        Returns:
            Dictionary with statistics
        """
        entries = self.get_todays_logs()

        stats = {
            'total_actions': len(entries),
            'successful': 0,
            'failed': 0,
            'approved': 0,
            'rejected': 0,
            'by_action_type': {}
        }

        for entry in entries:
            status = entry.get('status')

            if status == 'SUCCESS':
                stats['successful'] += 1
            elif status == 'FAILURE':
                stats['failed'] += 1
            elif status == 'APPROVED':
                stats['approved'] += 1
            elif status == 'REJECTED':
                stats['rejected'] += 1

            # Count by action type
            action_type = entry.get('action_type', 'UNKNOWN')
            if action_type not in stats['by_action_type']:
                stats['by_action_type'][action_type] = 0
            stats['by_action_type'][action_type] += 1

        return stats


# ============================================================================
# FOR TESTING: Run logger directly
# ============================================================================
if __name__ == "__main__":
    import sys

    print("Audit Logger – Test Mode")
    print("=" * 70)
    print()

    logger = AuditLogger()

    # Test logging
    print("Test 1: Log attempt")
    logger.log_attempt('EMAIL-SEND', 'test-action-001', {'to': 'test@example.com'})

    print("Test 2: Log success")
    logger.log_success('EMAIL-SEND', 'test-action-001', 1.234, {'recipients': ['test@example.com']})

    print("Test 3: Log failure")
    logger.log_failure('EMAIL-SEND', 'test-action-002', 'SMTP error', {'error_code': 500})

    print("Test 4: Log approval")
    logger.log_approval('EMAIL-SEND', 'test-action-003', 'human', 'Looks good')

    print("Test 5: Log rejection")
    logger.log_rejection('EMAIL-SEND', 'test-action-004', 'human', 'Wrong recipient')

    print()
    print("Reading today's logs...")
    logs = logger.get_todays_logs()

    print(f"Found {len(logs)} log entries")

    print()
    print("Statistics:")
    stats = logger.get_stats()

    for key, value in stats.items():
        if key == 'by_action_type':
            print(f"  {key}:")
            for action_type, count in value.items():
                print(f"    {action_type}: {count}")
        else:
            print(f"  {key}: {value}")

    print()
    print(f"Log file: {logger._get_log_file_path()}")
    print()
