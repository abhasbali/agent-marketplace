"""
MCP Server for Research Agent
Exposes the Research Agent as an MCP tool for Claude and other AI systems.
Allows external AI to retrieve and synthesize information on any topic.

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
mcp_server = Server("research-agent-mcp")

AGENT_URL = "http://localhost:8002/run"
AGENT_CARD_URL = "http://localhost:8002/card"

# MCP Tool definition
RESEARCH_TOOL = Tool(
    name="research",
    description="Expert research analyst that retrieves and synthesizes information on any topic. Provides structured insights, key findings, and confidence levels for research queries.",
    inputSchema={
        "type": "object",
        "properties": {
            "task": {
                "type": "string",
                "description": "The research query or topic to investigate"
            },
            "tool": {
                "type": "string",
                "description": "Preferred research tool: web_search, summarize, fact_check, compare, timeline, extract_entities",
                "enum": ["web_search", "summarize", "fact_check", "compare", "timeline", "extract_entities"]
            },
            "additional_context": {
                "type": "string",
                "description": "Additional context or requirements for the research"
            }
        },
        "required": ["task"]
    }
)


@mcp_server.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools - just the research agent."""
    return [RESEARCH_TOOL]


@mcp_server.call_tool()
async def call_tool(name: str, arguments: dict) -> Any:
    """Execute a tool call - call the research agent."""
    logger.info(f"MCP Tool call: {name}")
    
    if name != "research":
        return TextContent(
            type="text",
            text=f"Unknown tool: {name}. Available tools: research"
        )
    
    try:
        task = arguments.get("task", "")
        tool = arguments.get("tool")
        additional_context = arguments.get("additional_context", "")
        
        if not task:
            return TextContent(
                type="text",
                text="Error: 'task' parameter is required"
            )
        
        context = {}
        if tool:
            context["tool"] = tool
        if additional_context:
            context["additional_context"] = additional_context
        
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
                text=f"**Research Result**\n\n{json.dumps(result.get('result', {}), indent=2)}"
            )
        else:
            return TextContent(
                type="text",
                text=f"Research Error: {result.get('error', 'Unknown error')}"
            )
    
    except Exception as e:
        logger.error(f"Tool call error: {e}")
        return TextContent(
            type="text",
            text=f"Error calling research agent: {str(e)}"
        )


async def main():
    """Start the MCP server."""
    logger.info("Starting Research Agent MCP Server...")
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
