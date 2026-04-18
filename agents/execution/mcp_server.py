"""
MCP Server for Execution Agent
Exposes the Execution Agent as an MCP tool for Claude and other AI systems.
Allows external AI to execute tools, manage workflows, and run system actions.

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
mcp_server = Server("execution-agent-mcp")

AGENT_URL = "http://localhost:8005/run"
AGENT_CARD_URL = "http://localhost:8005/card"

# MCP Tool definition
EXECUTION_TOOL = Tool(
    name="execution",
    description="Expert execution agent that plans and carries out tool-based actions. Coordinates workflows, manages file operations, executes shell commands, and handles API calls safely in a sandboxed environment.",
    inputSchema={
        "type": "object",
        "properties": {
            "task": {
                "type": "string",
                "description": "The execution task (e.g., 'Execute this command', 'Create a file with...', 'Run this workflow')"
            },
            "tool": {
                "type": "string",
                "description": "Execution tool: shell_execute, file_read, file_write, http_request, workflow_trigger, schedule_task, monitor, validate",
                "enum": ["shell_execute", "file_read", "file_write", "http_request", "workflow_trigger", "schedule_task", "monitor", "validate"]
            },
            "command": {
                "type": "string",
                "description": "Command or action to execute (for shell, file operations, etc.)"
            }
        },
        "required": ["task"]
    }
)


@mcp_server.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools - just the execution agent."""
    return [EXECUTION_TOOL]


@mcp_server.call_tool()
async def call_tool(name: str, arguments: dict) -> Any:
    """Execute a tool call - call the execution agent."""
    logger.info(f"MCP Tool call: {name}")
    
    if name != "execution":
        return TextContent(
            type="text",
            text=f"Unknown tool: {name}. Available tools: execution"
        )
    
    try:
        task = arguments.get("task", "")
        tool = arguments.get("tool")
        command = arguments.get("command")
        
        if not task:
            return TextContent(
                type="text",
                text="Error: 'task' parameter is required"
            )
        
        context = {}
        if tool:
            context["tool"] = tool
        if command:
            context["command"] = command
        
        async with httpx.AsyncClient(timeout=120.0) as client:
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
                text=f"**Execution Result**\n\n{json.dumps(result.get('result', {}), indent=2)}"
            )
        else:
            return TextContent(
                type="text",
                text=f"Execution Error: {result.get('error', 'Unknown error')}"
            )
    
    except Exception as e:
        logger.error(f"Tool call error: {e}")
        return TextContent(
            type="text",
            text=f"Error calling execution agent: {str(e)}"
        )


async def main():
    """Start the MCP server."""
    logger.info("Starting Execution Agent MCP Server...")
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
