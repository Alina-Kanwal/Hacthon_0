#!/usr/bin/env python3
"""
Odoo MCP Server – Full JSON-RPC Implementation for Gold Tier

Complete Odoo Community v19+ integration with real JSON-RPC calls.
Supports draft invoice creation, posting, and account summaries.
"""

import os
import sys
import json
import time
import hashlib
from pathlib import Path
from datetime import datetime, date
from typing import Dict, Any, Optional, List, Tuple
from decimal import Decimal

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / '.env'
    load_dotenv(env_path)
except ImportError:
    pass

from logging_middleware import log_mcp_action, log_action


# ============================================================================
# ODOO JSON-RPC CLIENT
# ============================================================================

class OdooJSONRPCClient:
    """
    Real Odoo JSON-RPC client for Community v19+.

    Uses Python's xmlrpc library for JSON-RPC communication with Odoo.
    """

    def __init__(self, url: str, db: str, username: str, password: str):
        """
        Initialize Odoo JSON-RPC client.

        Args:
            url: Odoo server URL (e.g., http://localhost:8069)
            db: Database name
            username: Odoo username
            password: Odoo password
        """
        self.url = url
        self.db = db
        self.username = username
        self.password = password
        self.uid = None
        self._authenticated = False

        # Import xmlrpc
        try:
            import xmlrpc.client
            self.xmlrpc = xmlrpc.client
            self.common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
            self.models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
        except ImportError:
            raise ImportError(
                "xmlrpc client not available. Install with: pip install xmlrpc"
            )

    def authenticate(self) -> bool:
        """
        Authenticate with Odoo server.

        Returns:
            True if authentication successful
        """
        try:
            self.uid = self.common.authenticate(
                self.db,
                self.username,
                self.password,
                {}
            )

            if self.uid:
                self._authenticated = True
                log_action(
                    "odoo_auth_success",
                    {
                        "url": self.url,
                        "db": self.db,
                        "user": self.username,
                        "uid": self.uid
                    }
                )
                return True
            else:
                log_action(
                    "odoo_auth_failed",
                    {
                        "url": self.url,
                        "db": self.db,
                        "user": self.username
                    },
                    result="failure"
                )
                return False

        except Exception as e:
            log_action(
                "odoo_auth_error",
                {
                    "url": self.url,
                    "error": str(e)
                },
                result="failure"
            )
            return False

    def is_authenticated(self) -> bool:
        """Check if client is authenticated."""
        return self._authenticated and self.uid is not None

    def execute_kw(
        self,
        model: str,
        method: str,
        domain: List = None,
        fields: List = None,
        kwargs: Dict = None
    ) -> Any:
        """
        Execute Odoo model method.

        Args:
            model: Odoo model name (e.g., 'account.move')
            method: Method name (e.g., 'search_read')
            domain: Search domain
            fields: Fields to return
            kwargs: Additional keyword arguments

        Returns:
            Method result
        """
        if not self.is_authenticated():
            raise Exception("Not authenticated with Odoo")

        domain = domain or []
        fields = fields or []
        kwargs = kwargs or {}

        try:
            result = self.models.execute_kw(
                self.db,
                self.uid,
                self.password,
                model,
                method,
                domain,
                {**{'fields': fields}, **kwargs}
            )
            return result
        except Exception as e:
            log_action(
                "odoo_execute_error",
                {
                    "model": model,
                    "method": method,
                    "error": str(e)
                },
                result="failure"
            )
            raise

    def create_record(self, model: str, values: Dict) -> Optional[int]:
        """
        Create a new record in Odoo.

        Args:
            model: Model name
            values: Field values

        Returns:
            Created record ID or None
        """
        try:
            record_id = self.models.execute_kw(
                self.db,
                self.uid,
                self.password,
                model,
                'create',
                [values]
            )

            log_mcp_action(
                mcp_server="odoo",
                action="create_record",
                target=f"{model}_{record_id}",
                result="success",
                metadata={"model": model, "record_id": record_id}
            )

            return record_id

        except Exception as e:
            log_mcp_action(
                mcp_server="odoo",
                action="create_record",
                target=model,
                result="failure",
                error=str(e)
            )
            return None

    def read_record(self, model: str, record_id: int, fields: List = None) -> Optional[Dict]:
        """
        Read a record from Odoo.

        Args:
            model: Model name
            record_id: Record ID
            fields: Fields to read

        Returns:
            Record data or None
        """
        try:
            fields = fields or []
            result = self.models.execute_kw(
                self.db,
                self.uid,
                self.password,
                model,
                'read',
                [[record_id]],
                {'fields': fields}
            )

            if result and len(result) > 0:
                return result[0]
            return None

        except Exception as e:
            log_mcp_action(
                mcp_server="odoo",
                action="read_record",
                target=f"{model}_{record_id}",
                result="failure",
                error=str(e)
            )
            return None

    def write_record(self, model: str, record_id: int, values: Dict) -> bool:
        """
        Update a record in Odoo.

        Args:
            model: Model name
            record_id: Record ID
            values: Field values to update

        Returns:
            True if successful
        """
        try:
            self.models.execute_kw(
                self.db,
                self.uid,
                self.password,
                model,
                'write',
                [[record_id], values]
            )

            log_mcp_action(
                mcp_server="odoo",
                action="write_record",
                target=f"{model}_{record_id}",
                result="success"
            )

            return True

        except Exception as e:
            log_mcp_action(
                mcp_server="odoo",
                action="write_record",
                target=f"{model}_{record_id}",
                result="failure",
                error=str(e)
            )
            return False

    def call_method(self, model: str, method: str, ids: List = None, kwargs: Dict = None) -> Any:
        """
        Call a method on Odoo records.

        Args:
            model: Model name
            method: Method name
            ids: Record IDs
            kwargs: Additional arguments

        Returns:
            Method result
        """
        try:
            ids = ids or []
            kwargs = kwargs or {}

            result = self.models.execute_kw(
                self.db,
                self.uid,
                self.password,
                model,
                method,
                [ids] if ids else [],
                kwargs
            )

            return result

        except Exception as e:
            log_mcp_action(
                mcp_server="odoo",
                action="call_method",
                target=f"{model}.{method}",
                result="failure",
                error=str(e)
            )
            raise


# ============================================================================
# ODOO MCP SERVER
# ============================================================================

class OdooMCPServer:
    """
    Full Odoo MCP Server with real JSON-RPC integration.

    Features:
    - Create draft invoices
    - Post invoices (with HITL approval check)
    - Read account summaries
    - Error recovery with retries
    - Graceful degradation when Odoo is down
    """

    # Approval threshold
    APPROVAL_THRESHOLD = float(os.getenv('ODOO_APPROVAL_THRESHOLD', '100.0'))

    # Retry configuration
    MAX_RETRIES = int(os.getenv('ODOO_MAX_RETRIES', '3'))
    RETRY_DELAY = float(os.getenv('ODOO_RETRY_DELAY', '1.0'))

    def __init__(self):
        """Initialize Odoo MCP server."""
        # Load configuration
        self.odoo_url = os.getenv('ODOO_URL', 'http://localhost:8069')
        self.odoo_db = os.getenv('ODOO_DB', 'prod_db')
        self.odoo_user = os.getenv('ODOO_USER', 'admin')
        self.odoo_password = os.getenv('ODOO_PASSWORD', 'admin')

        # Check for stub mode (for testing)
        self.stub_mode = os.getenv('ODOO_STUB_MODE', 'false').lower() == 'true'
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'

        # Initialize client (only if not in stub mode)
        self.client = None
        if not self.stub_mode:
            self.client = OdooJSONRPCClient(
                self.odoo_url,
                self.odoo_db,
                self.odoo_user,
                self.odoo_password
            )

    def _ensure_connection(self) -> bool:
        """
        Ensure Odoo connection is active.

        Returns:
            True if connected
        """
        if self.stub_mode or self.dry_run:
            return True

        if self.client is None:
            return False

        if not self.client.is_authenticated():
            return self.client.authenticate()

        return True

    def _retry_on_failure(self, func, *args, **kwargs) -> Any:
        """
        Retry function call on failure.

        Args:
            func: Function to call
            *args: Positional arguments
            **kwargs: Keyword arguments

        Returns:
            Function result or None if all retries fail
        """
        last_error = None

        for attempt in range(self.MAX_RETRIES):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                last_error = e
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY)
                    continue

        # All retries failed
        log_action(
            "odoo_retry_failed",
            {
                "attempts": self.MAX_RETRIES,
                "error": str(last_error)
            },
            result="failure"
        )
        return None

    def create_draft_invoice(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a draft invoice in Odoo.

        Args:
            payload: Dictionary containing:
                - partner_id: Customer ID (required)
                - invoice_lines: List of invoice line items (required)
                - currency_id: Currency ID (optional)
                - payment_term_id: Payment term ID (optional)
                - date_invoice: Invoice date (optional)
                - comment: Invoice note (optional)

        Returns:
            Dictionary with success status and invoice details
        """
        timestamp = datetime.now().isoformat()

        try:
            # Validate required fields
            if 'partner_id' not in payload:
                raise ValueError("partner_id is required")

            if 'invoice_lines' not in payload or not payload['invoice_lines']:
                raise ValueError("invoice_lines is required and must not be empty")

            # Calculate invoice total
            total_amount = 0.0
            for line in payload['invoice_lines']:
                quantity = float(line.get('quantity', 0))
                price = float(line.get('price_unit', 0))
                total_amount += quantity * price

            # Check if approval required
            approval_required = total_amount > self.APPROVAL_THRESHOLD

            # Stub or dry run mode
            if self.stub_mode or self.dry_run:
                invoice_id = f"STUB-{int(datetime.now().timestamp())}"

                result = {
                    'success': True,
                    'invoice_id': invoice_id,
                    'state': 'draft',
                    'total_amount': total_amount,
                    'approval_required': approval_required,
                    'message': 'Draft invoice created (stub mode)',
                    'warning': '⚠️ STUB MODE - No actual invoice created',
                    'timestamp': timestamp,
                    'stub_mode': True
                }

                log_mcp_action(
                    mcp_server="odoo",
                    action="create_draft_invoice",
                    target=f"partner_{payload['partner_id']}",
                    result="success",
                    metadata={
                        "invoice_id": invoice_id,
                        "total_amount": total_amount,
                        "approval_required": approval_required,
                        "stub_mode": True
                    }
                )

                return result

            # Ensure connection
            if not self._ensure_connection():
                raise Exception("Cannot connect to Odoo server")

            # Prepare invoice data for Odoo
            invoice_data = {
                'move_type': 'out_invoice',
                'partner_id': payload['partner_id'],
                'invoice_date': payload.get('date_invoice', date.today().isoformat()),
                'invoice_line_ids': [],
            }

            # Add optional fields
            if 'currency_id' in payload:
                invoice_data['currency_id'] = payload['currency_id']
            if 'payment_term_id' in payload:
                invoice_data['invoice_payment_term_id'] = payload['payment_term_id']
            if 'comment' in payload:
                invoice_data['narration'] = payload['comment']

            # Prepare invoice lines
            for line in payload['invoice_lines']:
                line_data = {
                    'name': line.get('name', 'Service/Product'),
                    'quantity': line.get('quantity', 1),
                    'price_unit': line.get('price_unit', 0.0),
                }

                if 'product_id' in line:
                    line_data['product_id'] = line['product_id']

                invoice_data['invoice_line_ids'].append((0, 0, line_data))

            # Create invoice with retry
            def create_invoice():
                return self.client.create_record('account.move', invoice_data)

            invoice_id = self._retry_on_failure(create_invoice)

            if invoice_id is None:
                raise Exception("Failed to create invoice after retries")

            result = {
                'success': True,
                'invoice_id': invoice_id,
                'state': 'draft',
                'total_amount': total_amount,
                'approval_required': approval_required,
                'message': 'Draft invoice created successfully',
                'timestamp': timestamp
            }

            # Add warning if approval required
            if approval_required:
                result['warning'] = (
                    f'⚠️ Invoice amount ${total_amount:.2f} exceeds threshold '
                    f'${self.APPROVAL_THRESHOLD:.2f}. Posting requires HITL approval.'
                )

            log_mcp_action(
                mcp_server="odoo",
                action="create_draft_invoice",
                target=f"partner_{payload['partner_id']}",
                result="success",
                metadata={
                    "invoice_id": invoice_id,
                    "total_amount": total_amount,
                    "approval_required": approval_required
                }
            )

            return result

        except Exception as e:
            log_mcp_action(
                mcp_server="odoo",
                action="create_draft_invoice",
                target=f"partner_{payload.get('partner_id', 'unknown')}",
                result="failure",
                error=str(e)
            )

            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to create draft invoice',
                'timestamp': timestamp
            }

    def post_invoice(self, invoice_id: int, force: bool = False) -> Dict[str, Any]:
        """
        Post a draft invoice in Odoo.

        ⚠️ IMPORTANT: Requires HITL approval for high-value invoices.

        Args:
            invoice_id: Invoice ID to post
            force: Force posting without approval check (use with caution)

        Returns:
            Dictionary with success status
        """
        timestamp = datetime.now().isoformat()

        try:
            # Stub or dry run mode
            if self.stub_mode or self.dry_run:
                result = {
                    'success': True,
                    'invoice_id': invoice_id,
                    'state': 'posted',
                    'message': 'Invoice posted (stub mode)',
                    'warning': '⚠️ STUB MODE - No actual posting occurred',
                    'timestamp': timestamp,
                    'stub_mode': True
                }

                log_mcp_action(
                    mcp_server="odoo",
                    action="post_invoice",
                    target=f"invoice_{invoice_id}",
                    result="success",
                    metadata={"invoice_id": invoice_id, "stub_mode": True}
                )

                return result

            # Ensure connection
            if not self._ensure_connection():
                raise Exception("Cannot connect to Odoo server")

            # Check invoice amount for approval requirement
            if not force:
                invoice = self.client.read_record(
                    'account.move',
                    invoice_id,
                    ['amount_total', 'state']
                )

                if not invoice:
                    raise Exception(f"Invoice {invoice_id} not found")

                if invoice['state'] != 'draft':
                    return {
                        'success': False,
                        'error': f'Invoice is not in draft state (current: {invoice["state"]})',
                        'invoice_id': invoice_id,
                        'timestamp': timestamp
                    }

                amount = float(invoice.get('amount_total', 0))
                if amount > self.APPROVAL_THRESHOLD:
                    return {
                        'success': False,
                        'error': 'HITL approval required',
                        'invoice_id': invoice_id,
                        'amount': amount,
                        'threshold': self.APPROVAL_THRESHOLD,
                        'message': (
                            f'Invoice amount ${amount:.2f} exceeds threshold '
                            f'${self.APPROVAL_THRESHOLD:.2f}. Requires HITL approval.'
                        ),
                        'requires_approval': True,
                        'timestamp': timestamp
                    }

            # Post invoice with retry
            def post():
                return self.client.call_method('account.move', 'action_post', [invoice_id])

            self._retry_on_failure(post)

            result = {
                'success': True,
                'invoice_id': invoice_id,
                'state': 'posted',
                'message': 'Invoice posted successfully',
                'timestamp': timestamp
            }

            log_mcp_action(
                mcp_server="odoo",
                action="post_invoice",
                target=f"invoice_{invoice_id}",
                result="success",
                metadata={"invoice_id": invoice_id, "forced": force}
            )

            return result

        except Exception as e:
            log_mcp_action(
                mcp_server="odoo",
                action="post_invoice",
                target=f"invoice_{invoice_id}",
                result="failure",
                error=str(e)
            )

            return {
                'success': False,
                'error': str(e),
                'invoice_id': invoice_id,
                'message': 'Failed to post invoice',
                'timestamp': timestamp
            }

    def read_account_summary(self, days: int = 30) -> Dict[str, Any]:
        """
        Read account summary from Odoo.

        Args:
            days: Number of days to look back (default: 30)

        Returns:
            Dictionary with account summary
        """
        timestamp = datetime.now().isoformat()

        try:
            # Stub or dry run mode
            if self.stub_mode or self.dry_run:
                # Generate mock summary
                summary = {
                    'success': True,
                    'period_days': days,
                    'total_revenue': 0.0,
                    'invoice_count': 0,
                    'posted_invoices': 0,
                    'draft_invoices': 0,
                    'paid_invoices': 0,
                    'outstanding_amount': 0.0,
                    'message': 'Account summary (stub mode)',
                    'warning': '⚠️ STUB MODE - Mock data',
                    'timestamp': timestamp,
                    'stub_mode': True
                }

                log_mcp_action(
                    mcp_server="odoo",
                    action="read_account_summary",
                    target="account_summary",
                    result="success",
                    metadata={"days": days, "stub_mode": True}
                )

                return summary

            # Ensure connection
            if not self._ensure_connection():
                raise Exception("Cannot connect to Odoo server")

            # Calculate date range
            from datetime import timedelta
            end_date = date.today()
            start_date = end_date - timedelta(days=days)

            # Search for invoices in date range
            def search_invoices():
                return self.client.execute_kw(
                    'account.move',
                    'search_read',
                    domain=[
                        ['move_type', '=', 'out_invoice'],
                        ['invoice_date', '>=', start_date.isoformat()],
                        ['invoice_date', '<=', end_date.isoformat()]
                    ],
                    fields=[
                        'id', 'state', 'amount_total', 'payment_status',
                        'invoice_date', 'partner_id'
                    ]
                )

            invoices = self._retry_on_failure(search_invoices)

            if invoices is None:
                raise Exception("Failed to fetch invoices after retries")

            # Calculate summary
            total_revenue = 0.0
            invoice_count = len(invoices)
            posted_invoices = 0
            draft_invoices = 0
            paid_invoices = 0
            outstanding_amount = 0.0

            for invoice in invoices:
                amount = float(invoice.get('amount_total', 0))
                state = invoice.get('state', '')
                payment_status = invoice.get('payment_status', '')

                if state == 'posted':
                    posted_invoices += 1
                    total_revenue += amount
                elif state == 'draft':
                    draft_invoices += 1

                if payment_status == 'paid':
                    paid_invoices += 1
                else:
                    outstanding_amount += amount

            summary = {
                'success': True,
                'period_days': days,
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'total_revenue': round(total_revenue, 2),
                'invoice_count': invoice_count,
                'posted_invoices': posted_invoices,
                'draft_invoices': draft_invoices,
                'paid_invoices': paid_invoices,
                'outstanding_amount': round(outstanding_amount, 2),
                'average_invoice': round(total_revenue / posted_invoices, 2) if posted_invoices > 0 else 0,
                'payment_rate': round(paid_invoices / posted_invoices * 100, 2) if posted_invoices > 0 else 0,
                'timestamp': timestamp
            }

            log_mcp_action(
                mcp_server="odoo",
                action="read_account_summary",
                target="account_summary",
                result="success",
                metadata={
                    "days": days,
                    "total_revenue": total_revenue,
                    "invoice_count": invoice_count
                }
            )

            return summary

        except Exception as e:
            log_mcp_action(
                mcp_server="odoo",
                action="read_account_summary",
                target="account_summary",
                result="failure",
                error=str(e)
            )

            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to read account summary',
                'timestamp': timestamp
            }

    def health_check(self) -> Dict[str, Any]:
        """
        Check Odoo server health.

        Returns:
            Health status dictionary
        """
        if self.stub_mode:
            return {
                'status': 'healthy',
                'mode': 'stub',
                'message': 'Odoo MCP server in stub mode (no actual connection)',
                'odoo_url': self.odoo_url,
                'odoo_db': self.odoo_db
            }

        if self.dry_run:
            return {
                'status': 'healthy',
                'mode': 'dry_run',
                'message': 'Odoo MCP server in dry_run mode',
                'odoo_url': self.odoo_url,
                'odoo_db': self.odoo_db
            }

        try:
            if self.client and self.client.authenticate():
                return {
                    'status': 'healthy',
                    'mode': 'production',
                    'message': 'Connected to Odoo server',
                    'odoo_url': self.odoo_url,
                    'odoo_db': self.odoo_db,
                    'authenticated': True,
                    'uid': self.client.uid
                }
            else:
                return {
                    'status': 'unhealthy',
                    'mode': 'production',
                    'message': 'Failed to authenticate with Odoo',
                    'odoo_url': self.odoo_url,
                    'odoo_db': self.odoo_db,
                    'authenticated': False
                }
        except Exception as e:
            return {
                'status': 'error',
                'mode': 'production',
                'message': f'Odoo connection error: {e}',
                'odoo_url': self.odoo_url,
                'error': str(e)
            }


# ============================================================================
# SKILL FUNCTIONS FOR OLLAMA
# ============================================================================

def create_draft_invoice_odoo(
    partner_id: int,
    invoice_lines: list,
    **kwargs
) -> Dict[str, Any]:
    """
    Create a draft invoice in Odoo (for Ollama tool calling).

    This function is designed to be called by Ollama as a tool.

    Args:
        partner_id: Customer ID in Odoo
        invoice_lines: List of invoice line items
            Each line: {product_id, quantity, price_unit, name}
        **kwargs: Additional invoice parameters

    Returns:
        Result dictionary with invoice_id and status
    """
    server = OdooMCPServer()

    payload = {
        'partner_id': partner_id,
        'invoice_lines': invoice_lines,
        **kwargs
    }

    return server.create_draft_invoice(payload)


def post_invoice_odoo(
    invoice_id: int,
    force: bool = False
) -> Dict[str, Any]:
    """
    Post a draft invoice in Odoo (for Ollama tool calling).

    Args:
        invoice_id: Invoice ID to post
        force: Force posting without approval check

    Returns:
        Result dictionary with posting status
    """
    server = OdooMCPServer()
    return server.post_invoice(invoice_id, force=force)


def read_account_summary_odoo(days: int = 30) -> Dict[str, Any]:
    """
    Read account summary from Odoo (for Ollama tool calling).

    Args:
        days: Number of days to look back

    Returns:
        Account summary dictionary
    """
    server = OdooMCPServer()
    return server.read_account_summary(days)


# ============================================================================
# MAIN & TESTING
# ============================================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Odoo MCP Server")
    parser.add_argument("--test-invoice", action="store_true", help="Test invoice creation")
    parser.add_argument("--test-summary", action="store_true", help="Test account summary")
    parser.add_argument("--health", action="store_true", help="Health check")
    parser.add_argument("--partner-id", type=int, default=1, help="Partner ID for test")

    args = parser.parse_args()

    server = OdooMCPServer()

    # Health check
    if args.health:
        health = server.health_check()
        print(json.dumps(health, indent=2))
        sys.exit(0)

    # Test invoice creation
    if args.test_invoice:
        print("Testing invoice creation...")

        test_invoice = {
            'partner_id': args.partner_id,
            'invoice_lines': [
                {
                    'product_id': 1,
                    'name': 'Test Product',
                    'quantity': 2,
                    'price_unit': 99.99
                }
            ]
        }

        result = server.create_draft_invoice(test_invoice)
        print(json.dumps(result, indent=2))

        if result.get('success'):
            invoice_id = result.get('invoice_id')
            if isinstance(invoice_id, int) and not server.stub_mode:
                print(f"\nTesting invoice posting for ID {invoice_id}...")
                post_result = server.post_invoice(invoice_id, force=True)
                print(json.dumps(post_result, indent=2))

        sys.exit(0)

    # Test account summary
    if args.test_summary:
        print("Testing account summary...")
        result = server.read_account_summary(days=30)
        print(json.dumps(result, indent=2))
        sys.exit(0)

    # Default: show help
    parser.print_help()
