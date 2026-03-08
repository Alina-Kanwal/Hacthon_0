#!/usr/bin/env python3
"""
Odoo MCP Server – Main Server Module

Model Context Protocol (MCP) server for Odoo ERP integration.
"""

from . import OdooMCPServer, create_draft_invoice_odoo

__all__ = ['OdooMCPServer', 'create_draft_invoice_odoo']
