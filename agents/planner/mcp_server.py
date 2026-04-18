"""
MCP Server for Planner Agent
Exposes the Planner Agent as an MCP tool for Claude and other AI systems.
Allows external AI to decompose complex tasks into structured subtasks.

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
mcp_server = Server("planner-agent-mcp")

AGENT_URL = "http://localhost:8001/run"
AGENT_CARD_URL = "http://localhost:8001/card"

# MCP Tool definition
PLANNER_TOOL = Tool(
    name="planner",
    description="Decompose complex tasks into structured subtasks. The planner agent breaks down user requests into specific, actionable steps for specialized agents (research, code, data, execution).",
    inputSchema={
        "type": "object",
        "properties": {
            "task": {
                "type": "string",
                "description": "The complex task or user request to decompose"
            },
            "context": {
                "type": "object",
                "description": "Optional context information (constraints, preferences, etc.)",
                "additionalProperties": True
            }
        },
        "required": ["task"]
    }
)


@mcp_server.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools - just the planner."""
    return [PLANNER_TOOL]


@mcp_server.call_tool()
async def call_tool(name: str, arguments: dict) -> Any:
    """Execute a tool call - call the planner agent."""
    logger.info(f"MCP Tool call: {name}")
    
    if name != "planner":
        return TextContent(
            type="text",
            text=f"Unknown tool: {name}. Available tools: planner"
        )
    
    try:
        task = arguments.get("task", "")
        context = arguments.get("context", {})
        
        if not task:
            return TextContent(
                type="text",
                text="Error: 'task' parameter is required"
            )
        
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
                text=f"**Planner Result**\n\n{json.dumps(result.get('result', {}), indent=2)}"
            )
        else:
            return TextContent(
                type="text",
                text=f"Planner Error: {result.get('error', 'Unknown error')}"
            )
    
    except Exception as e:
        logger.error(f"Tool call error: {e}")
        return TextContent(
            type="text",
            text=f"Error calling planner agent: {str(e)}"
        )


async def main():
    """Start the MCP server."""
    logger.info("Starting Planner Agent MCP Server...")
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
