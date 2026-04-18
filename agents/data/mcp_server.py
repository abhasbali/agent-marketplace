"""
MCP Server for Data Agent
Exposes the Data Agent as an MCP tool for Claude and other AI systems.
Allows external AI to analyze datasets, generate SQL, and provide ML recommendations.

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
mcp_server = Server("data-agent-mcp")

AGENT_URL = "http://localhost:8004/run"
AGENT_CARD_URL = "http://localhost:8004/card"

# MCP Tool definition
DATA_TOOL = Tool(
    name="data",
    description="Expert data scientist that analyzes datasets, generates SQL queries, recommends ML models, and provides actionable insights. Handles statistical analysis, visualization design, and data quality assessment.",
    inputSchema={
        "type": "object",
        "properties": {
            "task": {
                "type": "string",
                "description": "The data analysis task (e.g., 'Analyze sales trends', 'Generate SQL to find...', 'Recommend ML model for...')"
            },
            "tool": {
                "type": "string",
                "description": "Preferred analysis tool: data_analyze, sql_generate, ml_recommend, data_visualize, stats_compute, data_clean, schema_design, pipeline_design",
                "enum": ["data_analyze", "sql_generate", "ml_recommend", "data_visualize", "stats_compute", "data_clean", "schema_design", "pipeline_design"]
            },
            "dataset": {
                "type": "object",
                "description": "Dataset metadata (name, columns, size, sample rows, etc.)",
                "additionalProperties": True
            }
        },
        "required": ["task"]
    }
)


@mcp_server.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools - just the data agent."""
    return [DATA_TOOL]


@mcp_server.call_tool()
async def call_tool(name: str, arguments: dict) -> Any:
    """Execute a tool call - call the data agent."""
    logger.info(f"MCP Tool call: {name}")
    
    if name != "data":
        return TextContent(
            type="text",
            text=f"Unknown tool: {name}. Available tools: data"
        )
    
    try:
        task = arguments.get("task", "")
        tool = arguments.get("tool")
        dataset = arguments.get("dataset", {})
        
        if not task:
            return TextContent(
                type="text",
                text="Error: 'task' parameter is required"
            )
        
        context = {}
        if tool:
            context["tool"] = tool
        if dataset:
            context["dataset"] = dataset
        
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
                text=f"**Data Agent Result**\n\n{json.dumps(result.get('result', {}), indent=2)}"
            )
        else:
            return TextContent(
                type="text",
                text=f"Data Agent Error: {result.get('error', 'Unknown error')}"
            )
    
    except Exception as e:
        logger.error(f"Tool call error: {e}")
        return TextContent(
            type="text",
            text=f"Error calling data agent: {str(e)}"
        )


async def main():
    """Start the MCP server."""
    logger.info("Starting Data Agent MCP Server...")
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
