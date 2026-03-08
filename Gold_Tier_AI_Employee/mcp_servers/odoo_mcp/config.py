#!/usr/bin/env python3
"""
Odoo MCP Server Configuration

Loads Odoo connection settings from environment variables.
"""

import os
from pathlib import Path
from typing import Dict, Any

# Try to load .env file
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent.parent / '.env'
    load_dotenv(env_path)
except ImportError:
    pass


class OdooConfig:
    """Odoo configuration loader."""

    def __init__(self):
        """Initialize Odoo configuration."""
        pass

    def get_config(self) -> Dict[str, Any]:
        """
        Get Odoo configuration from environment.

        Returns:
            Dictionary with Odoo settings
        """
        return {
            'url': os.getenv('ODOO_URL', 'http://localhost:8069'),
            'db': os.getenv('ODOO_DB', 'prod_db'),
            'user': os.getenv('ODOO_USER', 'admin'),
            'password': os.getenv('ODOO_PASSWORD', 'admin'),
            'stub_mode': os.getenv('ODOO_STUB_MODE', 'true').lower() == 'true',
            'dry_run': os.getenv('DRY_RUN', 'false').lower() == 'true',
        }

    def get_jsonrpc_config(self) -> Dict[str, Any]:
        """
        Get JSON-RPC specific configuration.

        Returns:
            Dictionary with JSON-RPC settings
        """
        config = self.get_config()
        return {
            'url': f"{config['url']}/jsonrpc",
            'db': config['db'],
            'user': config['user'],
            'password': config['password'],
            'stub_mode': config['stub_mode'],
        }
