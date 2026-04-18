"""
MCP Server for Code Agent
Exposes the Code Agent as an MCP tool for Claude and other AI systems.
Allows external AI to generate, debug, refactor, and review code.

Usage:
    python mcp_server.py
"""
import asyncio
import json
import logging
import sys
import os
from typing import Any

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

try:
    from mcp.server import Server
    from mcp.types import Tool, TextContent
except ImportError:
    print("ERROR: MCP not installed. Run: pip install mcp")
    sys.exit(1)

import httpx

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize MCP Server
mcp_server = Server("code-agent-mcp")

AGENT_URL = "http://localhost:8003/run"
AGENT_CARD_URL = "http://localhost:8003/card"

# MCP Tool definition
CODE_TOOL = Tool(
    name="code",
    description="Expert software engineer that generates, debugs, refactors, and reviews production-ready code in any language or framework. Provides complete, working code with explanations.",
    inputSchema={
        "type": "object",
        "properties": {
            "task": {
                "type": "string",
                "description": "The code task (e.g., 'Generate a Python function to...', 'Debug this code...', 'Refactor...')"
            },
            "language": {
                "type": "string",
                "description": "Programming language (e.g., python, javascript, java, cpp, go). Default: auto-detect"
            },
            "action": {
                "type": "string",
                "description": "Type of action: generate, debug, explain, refactor, review, test",
                "enum": ["generate", "debug", "explain", "refactor", "review", "test"]
            },
            "existing_code": {
                "type": "string",
                "description": "Existing code to debug, refactor, or review (if applicable)"
            }
        },
        "required": ["task"]
    }
)


@mcp_server.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools - just the code agent."""
    return [CODE_TOOL]


@mcp_server.call_tool()
async def call_tool(name: str, arguments: dict) -> Any:
    """Execute a tool call - call the code agent."""
    logger.info(f"MCP Tool call: {name}")
    
    if name != "code":
        return TextContent(
            type="text",
            text=f"Unknown tool: {name}. Available tools: code"
        )
    
    try:
        task = arguments.get("task", "")
        language = arguments.get("language")
        action = arguments.get("action")
        existing_code = arguments.get("existing_code", "")
        
        if not task:
            return TextContent(
                type="text",
                text="Error: 'task' parameter is required"
            )
        
        context = {}
        if language:
            context["language"] = language
        if action:
            context["action"] = action
        if existing_code:
            context["existing_code"] = existing_code
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                AGENT_URL,
                json={
                    "task": task,
                    "context": context
                }
            )
            response.raise_for_status()
            result = response.json()
        
        if result.get("success"):
            return TextContent(
                type="text",
                text=f"**Code Agent Result**\n\n{json.dumps(result.get('result', {}), indent=2)}"
            )
        else:
            return TextContent(
                type="text",
                text=f"Code Agent Error: {result.get('error', 'Unknown error')}"
            )
    
    except Exception as e:
        logger.error(f"Tool call error: {e}")
        return TextContent(
            type="text",
            text=f"Error calling code agent: {str(e)}"
        )


async def main():
    """Start the MCP server."""
    logger.info("Starting Code Agent MCP Server...")
    logger.info(f"Agent endpoint: {AGENT_URL}")
    logger.info("Waiting for tool calls from Claude/AI systems...")
    
    async with mcp_server:
        await mcp_server.wait_for_shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)
