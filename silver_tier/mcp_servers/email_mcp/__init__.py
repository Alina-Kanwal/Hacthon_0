"""
Email MCP Server – Silver Tier

Model Context Protocol (MCP) server for sending emails via SMTP.

This server provides a secure interface for sending emails after HITL approval.
All credentials are loaded from environment variables - never stored in code.
"""

from .server import EmailMCPServer

__all__ = ['EmailMCPServer']
