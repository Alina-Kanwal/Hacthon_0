#!/usr/bin/env python3
"""
Approval Handler – Gold Tier HITL System

Watches /Pending_Approval/ for human decisions on high-risk actions:
- Moves to /Approved/ → Resume Ralph loop with approval
- Moves to /Rejected/ → Log rejection and stop task
- 24h timeout → Auto-reject with timeout reason
- Console + email notifications

Integrates with Ralph Loop for pause/resume workflow.
"""

import os
import sys
import json
import time
import shutil
import re
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, asdict
import hashlib

# Load environment variables
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / '.env'
    load_dotenv(env_path)
except ImportError:
    pass

from logging_middleware import log_action


@dataclass
class ApprovalRequest:
    """Data class for approval requests."""
    approval_id: str
    task_id: str
    task_file: str
    task_summary: str
    proposed_action: str
    risk_level: str  # low, medium, high
    reasoning: str
    created_at: str
    expires_at: str
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ApprovalRequest':
        """Create from dictionary."""
        return cls(**data)


class ApprovalHandler:
    """
    Gold Tier approval handler for HITL workflow.

    Manages the complete approval lifecycle:
    - Watches /Pending_Approval/ for human decisions
    - Processes approvals (resume task) and rejections (stop task)
    - Handles timeouts (24h auto-reject)
    - Notifications (console + optional email)
    """

    # Approval timeout (default: 24 hours)
    APPROVAL_TIMEOUT_HOURS = int(os.getenv('APPROVAL_TIMEOUT_HOURS', '24'))

    # Folder paths
    MEMORY_DIR = Path(os.getenv('MEMORY_DIR', 'memory'))
    PENDING_DIR = MEMORY_DIR / 'Pending_Approval'
    APPROVED_DIR = MEMORY_DIR / 'Approved'
    REJECTED_DIR = MEMORY_DIR / 'Rejected'

    def __init__(self):
        """Initialize approval handler."""
        self.running = False

        # Ensure directories exist
        for dir_path in [self.PENDING_DIR, self.APPROVED_DIR, self.REJECTED_DIR]:
            dir_path.mkdir(parents=True, exist_ok=True)

        # State tracking
        self.processed_approvals: set = set()

    def log(self, message: str):
        """Log message with timestamp."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [APPROVAL-HANDLER] {message}")

    def generate_approval_id(self, task_file: str) -> str:
        """Generate unique approval ID."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = Path(task_file).stem
        hash_suffix = hashlib.md5(f"{task_file}{timestamp}".encode()).hexdigest()[:6]
        return f"apr_{timestamp}_{filename}_{hash_suffix}"

    def create_approval_request(
        self,
        task_id: str,
        task_file: str,
        task_summary: str,
        proposed_action: str,
        risk_level: str,
        reasoning: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create a new approval request.

        Args:
            task_id: Task identifier
            task_file: Original task file path
            task_summary: Summary of the task
            proposed_action: Action requiring approval
            risk_level: Risk level (low/medium/high)
            reasoning: Ollama's reasoning
            metadata: Additional metadata

        Returns:
            Approval ID
        """
        approval_id = self.generate_approval_id(task_file)

        # Calculate expiration
        created_at = datetime.now().isoformat()
        expires_at = (datetime.now() + timedelta(hours=self.APPROVAL_TIMEOUT_HOURS)).isoformat()

        # Create approval request
        request = ApprovalRequest(
            approval_id=approval_id,
            task_id=task_id,
            task_file=task_file,
            task_summary=task_summary,
            proposed_action=proposed_action,
            risk_level=risk_level,
            reasoning=reasoning,
            created_at=created_at,
            expires_at=expires_at,
            metadata=metadata or {}
        )

        # Create approval folder
        approval_folder = self.PENDING_DIR / approval_id
        approval_folder.mkdir(exist_ok=True)

        # Write approval_request.md
        request_md = self._format_approval_request(request)
        (approval_folder / 'approval_request.md').write_text(request_md, encoding='utf-8')

        # Write action_payload.json
        (approval_folder / 'action_payload.json').write_text(
            json.dumps(metadata.get('action_payload', {}), indent=2),
            encoding='utf-8'
        )

        # Write reasoning.md
        (approval_folder / 'reasoning.md').write_text(reasoning, encoding='utf-8')

        # Log approval creation
        log_action(
            "approval_created",
            {
                "approval_id": approval_id,
                "task_id": task_id,
                "risk_level": risk_level,
                "proposed_action": proposed_action
            },
            result="pending"
        )

        # Notify human
        self._notify_approval(request)

        return approval_id

    def _format_approval_request(self, request: ApprovalRequest) -> str:
        """Format approval request as markdown."""
        return f"""# Approval Request: {request.approval_id}

**Created:** {request.created_at}
**Expires:** {request.expires_at}
**Risk Level:** {request.risk_level.upper()}
**Task ID:** {request.task_id}

---

## Task Summary

{request.task_summary}

---

## Proposed Action

{request.proposed_action}

---

## Risk Assessment

**Level:** {request.risk_level.upper()}

**Reasoning:**

{request.reasoning}

---

## Action Details

See `action_payload.json` for full technical details.

---

## How to Approve/Reject

**To Approve:**
```bash
mv memory/Pending_Approval/{request.approval_id} memory/Approved/
```

**To Reject:**
```bash
mv memory/Pending_Approval/{request.approval_id} memory/Rejected/
# Add rejection reason in rejection_reason.md
```

**Approval Required By:** {request.expires_at}

---

*Generated by Digital FTE Gold Tier - Ollama-Powered Autonomous Employee*
"""

    def _notify_approval(self, request: ApprovalRequest):
        """Notify human about pending approval."""
        # Console notification
        self.log(f"🔔 APPROVAL REQUIRED: {request.approval_id}")
        self.log(f"   Risk Level: {request.risk_level.upper()}")
        self.log(f"   Task: {request.task_summary[:80]}...")
        self.log(f"   Action: {request.proposed_action[:80]}...")
        self.log(f"   Expires: {request.expires_at}")
        self.log(f"   Location: memory/Pending_Approval/{request.approval_id}/")

        # Optional email notification (stub)
        self._send_email_notification(request)

        # Log to file
        notification_log = self.PENDING_DIR / 'notifications.log'
        with open(notification_log, 'a', encoding='utf-8') as f:
            f.write(f"{datetime.now().isoformat()} | {request.approval_id} | {request.risk_level} | {request.task_summary}\n")

    def _send_email_notification(self, request: ApprovalRequest):
        """Send email notification (stub for future implementation)."""
        # TODO: Implement email notification
        # Would call email MCP with approval details
        pass

    def check_approvals(self) -> List[Dict[str, Any]]:
        """
        Check for approval decisions made by human.

        Returns:
            List of processed approvals
        """
        processed = []

        # Check for moved folders
        processed.extend(self._check_approved())
        processed.extend(self._check_rejected())
        processed.extend(self._check_timeouts())

        return processed

    def _check_approved(self) -> List[Dict[str, Any]]:
        """Check for approved requests."""
        processed = []

        if not self.APPROVED_DIR.exists():
            return processed

        for approval_folder in self.APPROVED_DIR.glob('apr_*'):
            if not approval_folder.is_dir():
                continue

            approval_id = approval_folder.name

            # Skip if already processed
            if approval_id in self.processed_approvals:
                continue

            # Load approval request
            request_file = approval_folder / 'approval_request.md'
            if not request_file.exists():
                self.log(f"⚠️  Missing approval_request.md in {approval_id}")
                continue

            # Parse approval request
            request = self._parse_approval_request(request_file)
            if not request:
                continue

            # Process approval
            self.log(f"✅ APPROVED: {approval_id}")
            self.log(f"   Task: {request.task_summary}")

            # Mark as processed
            self.processed_approvals.add(approval_id)

            # Log approval
            log_action(
                "approval_approved",
                {
                    "approval_id": approval_id,
                    "task_id": request.task_id,
                    "approved_at": datetime.now().isoformat()
                },
                result="approved"
            )

            # Move to Done (archive)
            archive_dir = self.MEMORY_DIR / 'Done' / 'Approvals'
            archive_dir.mkdir(parents=True, exist_ok=True)
            shutil.move(str(approval_folder), str(archive_dir / approval_id))

            # Return approval result for Ralph Loop resume
            processed.append({
                'approval_id': approval_id,
                'task_id': request.task_id,
                'decision': 'approved',
                'request': request.to_dict()
            })

        return processed

    def _check_rejected(self) -> List[Dict[str, Any]]:
        """Check for rejected requests."""
        processed = []

        if not self.REJECTED_DIR.exists():
            return processed

        for approval_folder in self.REJECTED_DIR.glob('apr_*'):
            if not approval_folder.is_dir():
                continue

            approval_id = approval_folder.name

            # Skip if already processed
            if approval_id in self.processed_approvals:
                continue

            # Load approval request
            request_file = approval_folder / 'approval_request.md'
            if not request_file.exists():
                self.log(f"⚠️  Missing approval_request.md in {approval_id}")
                continue

            # Parse approval request
            request = self._parse_approval_request(request_file)
            if not request:
                continue

            # Get rejection reason
            rejection_reason = "No reason provided"
            reason_file = approval_folder / 'rejection_reason.md'
            if reason_file.exists():
                rejection_reason = reason_file.read_text(encoding='utf-8').strip()

            # Process rejection
            self.log(f"❌ REJECTED: {approval_id}")
            self.log(f"   Reason: {rejection_reason}")

            # Mark as processed
            self.processed_approvals.add(approval_id)

            # Log rejection
            log_action(
                "approval_rejected",
                {
                    "approval_id": approval_id,
                    "task_id": request.task_id,
                    "rejected_at": datetime.now().isoformat(),
                    "reason": rejection_reason
                },
                result="rejected"
            )

            # Move to Done (archive)
            archive_dir = self.MEMORY_DIR / 'Done' / 'Rejections'
            archive_dir.mkdir(parents=True, exist_ok=True)
            shutil.move(str(approval_folder), str(archive_dir / approval_id))

            # Return rejection result
            processed.append({
                'approval_id': approval_id,
                'task_id': request.task_id,
                'decision': 'rejected',
                'reason': rejection_reason,
                'request': request.to_dict()
            })

        return processed

    def _check_timeouts(self) -> List[Dict[str, Any]]:
        """Check for timed-out approvals."""
        processed = []

        if not self.PENDING_DIR.exists():
            return processed

        now = datetime.now()

        for approval_folder in self.PENDING_DIR.glob('apr_*'):
            if not approval_folder.is_dir():
                continue

            approval_id = approval_folder.name

            # Load approval request
            request_file = approval_folder / 'approval_request.md'
            if not request_file.exists():
                continue

            # Parse approval request
            request = self._parse_approval_request(request_file)
            if not request:
                continue

            # Check if expired
            expires_at = datetime.fromisoformat(request.expires_at)

            if now > expires_at:
                # Process timeout
                self.log(f"⏰ TIMEOUT: {approval_id}")
                self.log(f"   Expired: {request.expires_at}")

                # Mark as processed
                self.processed_approvals.add(approval_id)

                # Log timeout
                log_action(
                    "approval_timeout",
                    {
                        "approval_id": approval_id,
                        "task_id": request.task_id,
                        "expired_at": request.expires_at
                    },
                    result="timeout"
                )

                # Move to Rejected
                rejection_dir = self.REJECTED_DIR
                rejection_dir.mkdir(parents=True, exist_ok=True)

                # Create timeout reason file
                timeout_reason = f"Approval request timed out after {self.APPROVAL_TIMEOUT_HOURS} hours.\n\nExpired: {request.expires_at}"

                # Move folder
                new_location = rejection_dir / approval_id
                shutil.move(str(approval_folder), str(new_location))

                # Write rejection reason
                (new_location / 'rejection_reason.md').write_text(
                    timeout_reason,
                    encoding='utf-8'
                )

                # Return timeout result
                processed.append({
                    'approval_id': approval_id,
                    'task_id': request.task_id,
                    'decision': 'timeout',
                    'reason': timeout_reason,
                    'request': request.to_dict()
                })

        return processed

    def _parse_approval_request(self, request_file: Path) -> Optional[ApprovalRequest]:
        """Parse approval_request.md into ApprovalRequest object."""
        try:
            content = request_file.read_text(encoding='utf-8')

            # Extract fields using regex
            approval_id_match = re.search(r'Approval Request: (apr_\S+)', content)
            task_id_match = re.search(r'\*\*Task ID:\*\* (\S+)', content)
            risk_level_match = re.search(r'\*\*Level:\*\* (\w+)', content)
            created_match = re.search(r'\*\*Created:\*\* ([^\n]+)', content)
            expires_match = re.search(r'\*\*Expires:\*\* ([^\n]+)', content)

            # Extract task summary
            summary_match = re.search(r'## Task Summary\n\n(.*?)\n\n---', content, re.DOTALL)
            task_summary = summary_match.group(1).strip() if summary_match else ""

            # Extract proposed action
            action_match = re.search(r'## Proposed Action\n\n(.*?)\n\n---', content, re.DOTALL)
            proposed_action = action_match.group(1).strip() if action_match else ""

            # Extract reasoning
            reasoning_match = re.search(r'\*\*Reasoning:\*\*\n\n(.*?)\n\n---', content, re.DOTALL)
            reasoning = reasoning_match.group(1).strip() if reasoning_match else ""

            if not approval_id_match or not task_id_match:
                return None

            request = ApprovalRequest(
                approval_id=approval_id_match.group(1),
                task_id=task_id_match.group(1),
                task_file="",  # Not stored in markdown
                task_summary=task_summary,
                proposed_action=proposed_action,
                risk_level=risk_level_match.group(1).lower() if risk_level_match else "medium",
                reasoning=reasoning,
                created_at=created_match.group(1) if created_match else datetime.now().isoformat(),
                expires_at=expires_match.group(1) if expires_match else datetime.now().isoformat(),
                metadata={}
            )

            return request

        except Exception as e:
            self.log(f"⚠️  Failed to parse approval request: {e}")
            return None

    def watch(self, interval: int = 30):
        """
        Watch for approval decisions continuously.

        Args:
            interval: Check interval in seconds (default: 30)
        """
        self.running = True
        self.log(f"▶️  Approval Handler watching (interval: {interval}s)")

        try:
            while self.running:
                # Check for approvals
                processed = self.check_approvals()

                if processed:
                    for item in processed:
                        decision = item['decision']
                        approval_id = item['approval_id']
                        task_id = item['task_id']

                        if decision == 'approved':
                            self.log(f"✅ Processing approval: {approval_id}")
                            # TODO: Resume Ralph Loop for this task
                        elif decision == 'rejected':
                            self.log(f"❌ Processing rejection: {approval_id}")
                        elif decision == 'timeout':
                            self.log(f"⏰ Processing timeout: {approval_id}")

                # Wait for next check
                time.sleep(interval)

        except KeyboardInterrupt:
            self.log("🛑 Approval Handler stopped")
        finally:
            self.running = False


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def get_approval_handler() -> ApprovalHandler:
    """Get singleton approval handler instance."""
    return ApprovalHandler()


def create_approval_request(
    task_id: str,
    task_file: str,
    task_summary: str,
    proposed_action: str,
    risk_level: str,
    reasoning: str,
    metadata: Optional[Dict[str, Any]] = None
) -> str:
    """
    Create a new approval request.

    Returns:
        Approval ID
    """
    handler = get_approval_handler()
    return handler.create_approval_request(
        task_id=task_id,
        task_file=task_file,
        task_summary=task_summary,
        proposed_action=proposed_action,
        risk_level=risk_level,
        reasoning=reasoning,
        metadata=metadata
    )


def check_approvals() -> List[Dict[str, Any]]:
    """Check for approval decisions."""
    handler = get_approval_handler()
    return handler.check_approvals()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Approval Handler - Gold Tier HITL")
    parser.add_argument("--watch", action="store_true",
                       help="Watch mode - check for approvals every 30 seconds")
    parser.add_argument("--once", action="store_true",
                       help="Check once and exit")
    parser.add_argument("--interval", type=int, default=30,
                       help="Check interval in seconds (default: 30)")

    args = parser.parse_args()

    if args.once:
        print("Checking for approval decisions...")
        handler = ApprovalHandler()
        processed = handler.check_approvals()
        print(f"Processed {len(processed)} approval(s)")
    elif args.watch:
        handler = ApprovalHandler()
        handler.watch(interval=args.interval)
    else:
        print("Approval Handler - Gold Tier HITL")
        print("Use --watch or --once")
