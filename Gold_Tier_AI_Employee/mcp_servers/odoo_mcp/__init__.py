#!/usr/bin/env python3
"""
Odoo MCP Server – Gold Tier Stub

Model Context Protocol (MCP) server for Odoo ERP integration.

⚠️ IMPORTANT: This is a STUB implementation.
- Creates draft invoices only (no posting)
- Posting requires explicit HITL approval
- Uses JSON-RPC to localhost:8069
- No actual Odoo connection in stub mode

Future implementation:
- Full Odoo JSON-RPC client
- Invoice creation, customer management
- Product catalog sync
- Order processing
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent.parent / '.env'
    load_dotenv(env_path)
except ImportError:
    pass

from logging_middleware import log_mcp_action, log_action


class OdooMCPServer:
    """
    Odoo MCP Server – ERP integration for invoice creation (draft only).

    Methods:
    - create_draft_invoice(): Create draft invoice in Odoo
    - validate_invoice(): Validate invoice data
    - health_check(): Check Odoo connection

    Safety Rules:
    - DRAFT invoices only (no posting)
    - Posting requires explicit HITL approval
    - All actions logged
    """

    def __init__(self):
        """Initialize the Odoo MCP server."""
        # Check for DRY_RUN mode
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'

        # Odoo configuration
        self.odoo_url = os.getenv('ODOO_URL', 'http://localhost:8069')
        self.odoo_db = os.getenv('ODOO_DB', 'prod_db')
        self.odoo_user = os.getenv('ODOO_USER', 'admin')
        self.odoo_password = os.getenv('ODOO_PASSWORD', 'admin')

        # Stub mode (no actual connection)
        self.stub_mode = os.getenv('ODOO_STUB_MODE', 'true').lower() == 'true'

    def create_draft_invoice(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a draft invoice in Odoo.

        Args:
            payload: Dictionary containing:
                - partner_id: Customer ID (required)
                - invoice_lines: List of invoice line items (required)
                - currency_id: Currency ID (optional, default: company currency)
                - payment_term_id: Payment term ID (optional)
                - date_invoice: Invoice date (optional)
                - comment: Invoice note (optional)

        Returns:
            Dictionary with:
                - success: True/False
                - invoice_id: Created invoice ID
                - state: "draft" (always draft in this implementation)
                - message: Status message
                - warning: Warning about draft status
        """
        invoice_id = f"DRAFT-{int(datetime.now().timestamp())}"
        timestamp = datetime.now().isoformat()

        try:
            # Validate required fields
            if 'partner_id' not in payload:
                raise ValueError("partner_id is required")

            if 'invoice_lines' not in payload or not payload['invoice_lines']:
                raise ValueError("invoice_lines is required and must not be empty")

            # DRY_RUN or stub mode - just validate and return
            if self.dry_run or self.stub_mode:
                result = {
                    'success': True,
                    'invoice_id': invoice_id,
                    'state': 'draft',
                    'message': 'Draft invoice created (stub mode)',
                    'warning': '⚠️ This is a DRAFT invoice. Posting requires HITL approval.',
                    'timestamp': timestamp,
                    'dry_run': self.dry_run,
                    'stub_mode': self.stub_mode
                }

                log_mcp_action(
                    mcp_server="odoo",
                    action="create_draft_invoice",
                    target=f"partner_{payload.get('partner_id')}",
                    result="success",
                    metadata={
                        "invoice_id": invoice_id,
                        "line_count": len(payload.get('invoice_lines', [])),
                        "dry_run": self.dry_run,
                        "stub_mode": self.stub_mode
                    }
                )

                return result

            # Actual Odoo implementation would go here
            # For now, return stub response
            result = {
                'success': True,
                'invoice_id': invoice_id,
                'state': 'draft',
                'message': 'Draft invoice created (Odoo integration not yet implemented)',
                'warning': '⚠️ Odoo JSON-RPC integration pending. This is a stub response.',
                'timestamp': timestamp
            }

            log_mcp_action(
                mcp_server="odoo",
                action="create_draft_invoice",
                target=f"partner_{payload.get('partner_id')}",
                result="success",
                metadata={
                    "invoice_id": invoice_id,
                    "line_count": len(payload.get('invoice_lines', []))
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

    def validate_invoice(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate invoice data before creation.

        Args:
            payload: Invoice data to validate

        Returns:
            Dictionary with:
                - valid: True/False
                - errors: List of validation errors
                - warnings: List of warnings
        """
        errors = []
        warnings = []

        # Check required fields
        if 'partner_id' not in payload:
            errors.append("partner_id is required")

        if 'invoice_lines' not in payload:
            errors.append("invoice_lines is required")
        elif not payload['invoice_lines']:
            errors.append("invoice_lines must not be empty")
        else:
            # Validate each line
            for i, line in enumerate(payload['invoice_lines']):
                if 'product_id' not in line and 'name' not in line:
                    errors.append(f"Line {i+1}: must have product_id or name")
                if 'quantity' not in line:
                    errors.append(f"Line {i+1}: must have quantity")
                if 'price_unit' not in line:
                    warnings.append(f"Line {i+1}: missing price_unit, will use default")

        # Check for posting attempt (not allowed without HITL)
        if payload.get('post_immediately', False):
            warnings.append("⚠️ post_immediately=True requires explicit HITL approval")

        # Check invoice amount
        if 'invoice_lines' in payload:
            total_amount = 0
            for line in payload['invoice_lines']:
                quantity = line.get('quantity', 0)
                price = line.get('price_unit', 0)
                total_amount += quantity * price

            if total_amount > 10000:
                warnings.append(f"⚠️ Large invoice amount: ${total_amount:,.2f}")

        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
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
                'odoo_url': self.odoo_url
            }

        if self.dry_run:
            return {
                'status': 'healthy',
                'mode': 'dry_run',
                'message': 'Odoo MCP server in dry_run mode',
                'odoo_url': self.odoo_url
            }

        # Actual health check would go here
        return {
            'status': 'unknown',
            'message': 'Odoo JSON-RPC health check not yet implemented',
            'odoo_url': self.odoo_url
        }


# Skill function for Ollama to call
def create_draft_invoice_odoo(partner_id: int, invoice_lines: list, **kwargs) -> Dict[str, Any]:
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


if __name__ == "__main__":
    # Test Odoo MCP server
    print("Testing Odoo MCP Server...")

    server = OdooMCPServer()

    # Test health check
    health = server.health_check()
    print(f"Health: {json.dumps(health, indent=2)}")

    # Test validation
    test_invoice = {
        'partner_id': 123,
        'invoice_lines': [
            {
                'product_id': 456,
                'name': 'Test Product',
                'quantity': 2,
                'price_unit': 99.99
            }
        ]
    }

    validation = server.validate_invoice(test_invoice)
    print(f"Validation: {json.dumps(validation, indent=2)}")

    # Test draft creation
    result = server.create_draft_invoice(test_invoice)
    print(f"Result: {json.dumps(result, indent=2)}")

    print("✅ Odoo MCP server test complete")
