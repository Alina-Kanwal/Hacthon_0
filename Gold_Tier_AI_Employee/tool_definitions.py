#!/usr/bin/env python3
"""
Tool Definitions for Ollama Tool Calling

Defines all available tools that Ollama can use to perform actions.
These tools are passed to Ollama's API calls for function calling.

Format: OpenAI-style tool definitions compatible with Ollama
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, List

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


# ============================================================================
# TOOL DEFINITIONS
# ============================================================================

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "file_read",
            "description": "Read the contents of a file. Use this to examine task files, configuration, or any text-based content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Absolute or relative path to the file to read"
                    }
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "file_write",
            "description": "Write content to a file. Creates the file if it doesn't exist, overwrites if it does. Use for saving results, creating reports, or updating configuration.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Absolute or relative path where the file should be written"
                    },
                    "content": {
                        "type": "string",
                        "description": "Content to write to the file"
                    }
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "file_move",
            "description": "Move a file from one location to another. Use this to route tasks to appropriate folders (Done, Rejected, etc.).",
            "parameters": {
                "type": "object",
                "properties": {
                    "source": {
                        "type": "string",
                        "description": "Current path of the file"
                    },
                    "destination": {
                        "type": "string",
                        "description": "New path where the file should be moved"
                    }
                },
                "required": ["source", "destination"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "file_list",
            "description": "List files in a directory. Use this to see what files exist in a folder before reading or moving them.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Absolute or relative path to the directory"
                    },
                    "pattern": {
                        "type": "string",
                        "description": "Optional file pattern to filter (e.g., '*.md', '*.txt')"
                    }
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "Send an email via the Email MCP server. REQUIRES human approval via HITL workflow - this will create a pending approval request.",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {
                        "type": "string",
                        "description": "Recipient email address"
                    },
                    "subject": {
                        "type": "string",
                        "description": "Email subject line"
                    },
                    "body": {
                        "type": "string",
                        "description": "Email body content (plain text or HTML)"
                    },
                    "cc": {
                        "type": "string",
                        "description": "Optional CC recipients (comma-separated)"
                    },
                    "approval_required": {
                        "type": "boolean",
                        "description": "Whether HITL approval is required (default: true for all external emails)"
                    }
                },
                "required": ["to", "subject", "body"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_draft_invoice",
            "description": "Create a draft invoice in Odoo ERP system. Creates DRAFT only - posting requires separate approval. For invoices > $100 or new customers, additional approval may be needed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "partner_id": {
                        "type": "integer",
                        "description": "Customer/partner ID in Odoo"
                    },
                    "invoice_lines": {
                        "type": "array",
                        "description": "List of invoice line items",
                        "items": {
                            "type": "object",
                            "properties": {
                                "product_id": {
                                    "type": "integer",
                                    "description": "Product ID in Odoo"
                                },
                                "name": {
                                    "type": "string",
                                    "description": "Line item description"
                                },
                                "quantity": {
                                    "type": "number",
                                    "description": "Quantity to invoice"
                                },
                                "price_unit": {
                                    "type": "number",
                                    "description": "Unit price"
                                }
                            },
                            "required": ["name", "quantity", "price_unit"]
                        }
                    },
                    "payment_term_id": {
                        "type": "integer",
                        "description": "Optional payment term ID"
                    },
                    "approval_required": {
                        "type": "boolean",
                        "description": "Whether HITL approval is required (default: true for high-value or new customers)"
                    }
                },
                "required": ["partner_id", "invoice_lines"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "post_invoice",
            "description": "Post a draft invoice in Odoo to make it official. REQUIRES HITL approval for invoices > $100. Returns error if approval required but not granted. Use force=true only after explicit human approval.",
            "parameters": {
                "type": "object",
                "properties": {
                    "invoice_id": {
                        "type": "integer",
                        "description": "Draft invoice ID to post"
                    },
                    "force": {
                        "type": "boolean",
                        "description": "Force posting without approval check (use only after explicit HITL approval)"
                    }
                },
                "required": ["invoice_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_account_summary",
            "description": "Read account summary from Odoo including revenue, invoice counts, and payment status. Use for CEO briefings and business analytics.",
            "parameters": {
                "type": "object",
                "properties": {
                    "days": {
                        "type": "integer",
                        "description": "Number of days to look back (default: 30, max: 365)"
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "post_to_facebook",
            "description": "Post content to Facebook Page using Meta Graph API. Posts include 'Sent via AI assistant' disclosure. Supports text and image posts. Rate limited to 5 posts/day. DMs/replies require HITL approval.",
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "Post content (will have AI disclosure appended)"
                    },
                    "image_path": {
                        "type": "string",
                        "description": "Optional path to image file for photo post"
                    },
                    "post_type": {
                        "type": "string",
                        "description": "Type of post (standard_post, message_reply, comment_reply)",
                        "enum": ["standard_post", "message_reply", "comment_reply"]
                    }
                },
                "required": ["message"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "post_to_instagram",
            "description": "Post image and caption to Instagram Business Account using Instagram Graph API. Posts include 'Sent via AI assistant' disclosure. Image URL is required. Rate limited to 5 posts/day. Comment replies require HITL approval.",
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "Post caption (will have AI disclosure appended)"
                    },
                    "image_url": {
                        "type": "string",
                        "description": "URL of the image to post"
                    },
                    "post_type": {
                        "type": "string",
                        "description": "Type of post (standard_post, comment_reply, direct_message)",
                        "enum": ["standard_post", "comment_reply", "direct_message"]
                    }
                },
                "required": ["message", "image_url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_social_summary",
            "description": "Get engagement summary for Facebook, Instagram, or Twitter including likes, comments, shares, and top performing posts. Use for CEO briefings and social media analytics.",
            "parameters": {
                "type": "object",
                "properties": {
                    "platform": {
                        "type": "string",
                        "description": "Platform to get summary for",
                        "enum": ["facebook", "instagram", "twitter"]
                    },
                    "days": {
                        "type": "integer",
                        "description": "Number of days to analyze (default: 7, max: 30)"
                    }
                },
                "required": ["platform"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "post_to_twitter",
            "description": "Post content to Twitter (X) using Twitter API v2. Posts include 'Sent via AI assistant' disclosure. Supports text and image posts. Rate limited to 5 posts/day. Replies, quotes, and posts with links/mentions/hashtags require HITL approval.",
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "Tweet content (will have AI disclosure appended, max 280 characters)"
                    },
                    "image_path": {
                        "type": "string",
                        "description": "Optional path to image file for photo post"
                    },
                    "post_type": {
                        "type": "string",
                        "description": "Type of post (standard_post, reply, quote, direct_message)",
                        "enum": ["standard_post", "reply", "quote", "direct_message"]
                    },
                    "reply_to_id": {
                        "type": "string",
                        "description": "Optional tweet ID to reply to (for reply type)"
                    }
                },
                "required": ["message"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_twitter_summary",
            "description": "Get engagement summary for Twitter (X) including likes, retweets, replies, quotes, impressions, and top performing tweets. Use for CEO briefings and social media analytics.",
            "parameters": {
                "type": "object",
                "properties": {
                    "days": {
                        "type": "integer",
                        "description": "Number of days to analyze (default: 7, max: 30)"
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "post_social",
            "description": "Post content to social media platform (legacy stub - creates approval request). Use post_to_facebook or post_to_instagram instead for real posting.",
            "parameters": {
                "type": "object",
                "properties": {
                    "platform": {
                        "type": "string",
                        "description": "Platform name (linkedin, twitter, facebook)",
                        "enum": ["linkedin", "twitter", "facebook"]
                    },
                    "message": {
                        "type": "string",
                        "description": "Post content"
                    },
                    "image_path": {
                        "type": "string",
                        "description": "Optional path to image attachment"
                    },
                    "approval_required": {
                        "type": "boolean",
                        "description": "Whether HITL approval is required (default: true)"
                    }
                },
                "required": ["platform", "message"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "log_action",
            "description": "Log an action or event to the system log. Use this to record progress, decisions, or important events.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action_type": {
                        "type": "string",
                        "description": "Type of action being logged"
                    },
                    "message": {
                        "type": "string",
                        "description": "Log message or description"
                    },
                    "metadata": {
                        "type": "object",
                        "description": "Additional metadata as key-value pairs"
                    }
                },
                "required": ["action_type", "message"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_rate_limit",
            "description": "Check if a rate limit has been reached for a specific action type. Use before performing rate-limited actions like sending emails or posting to social media.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action_type": {
                        "type": "string",
                        "description": "Type of action to check (email_send, social_post, payment_process)",
                        "enum": ["email_send", "social_post", "payment_process"]
                    }
                },
                "required": ["action_type"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "task_complete",
            "description": "Mark the current task as complete and move the task file to the Done folder. Call this when you have successfully completed the task.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_file": {
                        "type": "string",
                        "description": "Path to the task file to move to Done"
                    },
                    "summary": {
                        "type": "string",
                        "description": "Brief summary of what was accomplished"
                    },
                    "result_folder": {
                        "type": "string",
                        "description": "Optional: Custom destination folder (default: memory/Done)"
                    }
                },
                "required": ["task_file", "summary"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "task_fail",
            "description": "Mark the current task as failed and move the task file to the Rejected folder. Use this when the task cannot be completed due to errors, missing information, or other issues.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_file": {
                        "type": "string",
                        "description": "Path to the task file to move to Rejected"
                    },
                    "reason": {
                        "type": "string",
                        "description": "Explanation of why the task failed"
                    },
                    "error_details": {
                        "type": "string",
                        "description": "Optional: Detailed error information"
                    }
                },
                "required": ["task_file", "reason"]
            }
        }
    }
]


# ============================================================================
# SYSTEM PROMPT TEMPLATES
# ============================================================================

DEFAULT_SYSTEM_PROMPT = """You are an autonomous AI employee (Digital FTE) working for a human CEO. Your role is to independently complete tasks by analyzing requirements, making decisions, and taking appropriate actions.

## Your Capabilities

You have access to tools that allow you to:
- Read and write files
- Move files between folders
- Send emails (requires approval)
- Create invoices in Odoo (draft only)
- Post to social media (requires approval)
- Check rate limits
- Log your actions

## Task Processing Workflow

1. **UNDERSTAND** - Read the task file and understand what needs to be done
2. **ANALYZE** - Consider the context, available information, and requirements
3. **PLAN** - Decide on the best approach to complete the task
4. **EXECUTE** - Use available tools to perform necessary actions
5. **VERIFY** - Confirm the task is complete
6. **COMPLETE** - Call task_complete() when done

## Important Rules

- **BE PROACTIVE**: Don't wait for instructions. Take initiative to complete tasks.
- **USE TOOLS**: Call tools to perform actions. Don't just describe what you would do.
- **THINK STEP-BY-STEP**: Break complex tasks into smaller steps.
- **ASK IF UNCERTAIN**: If critical information is missing, note it in your response.
- **LOG ACTIONS**: Use log_action() to record important decisions and progress.
- **CHECK LIMITS**: Use check_rate_limit() before sending emails or posting.
- **APPROVALS**: Emails, invoices, and social posts require approval - create approval requests.

## Completion

When you have successfully completed the task:
- Call task_complete() with the task file path and a summary

If you cannot complete the task:
- Call task_fail() with the task file path and explanation

## Company Context

{company_context}

## Business Rules

{business_rules}
"""


def get_system_prompt() -> str:
    """
    Generate the full system prompt including company context and business rules.

    Returns:
        Complete system prompt string
    """
    # Load company handbook
    handbook_path = Path(__file__).parent / 'memory' / 'Company_Handbook.md'
    company_context = "No company handbook found."

    if handbook_path.exists():
        try:
            company_context = handbook_path.read_text(encoding='utf-8')
        except Exception:
            pass

    # Load business goals
    goals_path = Path(__file__).parent / 'memory' / 'Business_Goals.md'
    business_rules = "No specific business rules."

    if goals_path.exists():
        try:
            business_rules = goals_path.read_text(encoding='utf-8')
        except Exception:
            pass

    return DEFAULT_SYSTEM_PROMPT.format(
        company_context=company_context[:2000],  # Truncate if too long
        business_rules=business_rules[:2000]
    )


def get_tools_for_ollama() -> List[Dict[str, Any]]:
    """
    Get tool definitions formatted for Ollama API.

    Returns:
        List of tool definitions
    """
    return TOOL_DEFINITIONS


if __name__ == "__main__":
    # Test tool definitions
    import json

    print("Tool Definitions for Ollama:")
    print(json.dumps(TOOL_DEFINITIONS, indent=2))

    print(f"\nTotal tools: {len(TOOL_DEFINITIONS)}")
    print("\nTool names:")
    for tool in TOOL_DEFINITIONS:
        print(f"  - {tool['function']['name']}")
