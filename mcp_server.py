"""
Unified MCP Server for AgentOS
Exposes all agents (planner, research, code, data, execution) as MCP tools for Claude and other AI systems.
This unified server can be used with Claude, ChatGPT, and other AI assistants to access your entire agent platform.

Startup:
    python mcp_server.py

Then configure your AI system to use this MCP server.
For Claude: Add to claude_desktop_config.json
For ChatGPT: Use as a custom tool
"""
import asyncio
import json
import logging
import sys
import os
from typing import Any

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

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
mcp_server = Server("agentOS-unified-mcp")

# Agent endpoints
AGENTS = {
    "orchestrator": {
        "url": "http://localhost:8010/run",
        "card_url": "http://localhost:8010/card",
        "description": "Master orchestrator that coordinates all agents. Send complex multi-step tasks here for intelligent routing.",
        "port": 8010
    },
    "planner": {
        "url": "http://localhost:8001/run",
        "card_url": "http://localhost:8001/card",
        "description": "Decomposes complex tasks into subtasks",
        "port": 8001
    },
    "research": {
        "url": "http://localhost:8002/run",
        "card_url": "http://localhost:8002/card",
        "description": "Research analyst that retrieves and synthesizes information",
        "port": 8002
    },
    "code": {
        "url": "http://localhost:8003/run",
        "card_url": "http://localhost:8003/card",
        "description": "Code generation, debugging, and review",
        "port": 8003
    },
    "data": {
        "url": "http://localhost:8004/run",
        "card_url": "http://localhost:8004/card",
        "description": "Data analysis, SQL generation, ML recommendations",
        "port": 8004
    },
    "execution": {
        "url": "http://localhost:8005/run",
        "card_url": "http://localhost:8005/card",
        "description": "Executes tools and manages workflows",
        "port": 8005
    }
}

# Define MCP tools for each agent
ORCHESTRATOR_TOOL = Tool(
    name="orchestrator",
    description="Master orchestrator that intelligently routes complex queries to the best agents. Coordinates multi-step tasks and provides comprehensive solutions.",
    inputSchema={
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Your question or task that needs to be solved"
            },
            "parallel": {
                "type": "boolean",
                "description": "Execute agent tasks in parallel for faster processing (default: false)"
            }
        },
        "required": ["query"]
    }
)

PLANNER_TOOL = Tool(
    name="planner",
    description="Decompose complex tasks into structured subtasks and execution plan",
    inputSchema={
        "type": "object",
        "properties": {
            "task": {
                "type": "string",
                "description": "The complex task to decompose"
            }
        },
        "required": ["task"]
    }
)

RESEARCH_TOOL = Tool(
    name="research",
    description="Research and synthesize information on any topic with structured insights",
    inputSchema={
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The research topic or question"
            },
            "tool": {
                "type": "string",
                "description": "Research tool: web_search, summarize, fact_check, compare, timeline, extract_entities"
            }
        },
        "required": ["query"]
    }
)

CODE_TOOL = Tool(
    name="code",
    description": "Generate, debug, refactor, and review code in any programming language",
    inputSchema={
        "type": "object",
        "properties": {
            "task": {
                "type": "string",
                "description": "Code task (generate, debug, refactor, review, test, explain)"
            },
            "language": {
                "type": "string",
                "description": "Programming language (python, javascript, java, cpp, go, etc.)"
            },
            "action": {
                "type": "string",
                "description": "Action type: generate, debug, explain, refactor, review, test"
            },
            "existing_code": {
                "type": "string",
                "description": "Existing code for debugging, refactoring or review"
            }
        },
        "required": ["task"]
    }
)

DATA_TOOL = Tool(
    name="data",
    description="Analyze datasets, generate SQL, recommend ML models, and provide insights",
    inputSchema={
        "type": "object",
        "properties": {
            "task": {
                "type": "string",
                "description": "Data analysis task"
            },
            "tool": {
                "type": "string",
                "description": "Tool: data_analyze, sql_generate, ml_recommend, data_visualize, stats_compute, data_clean, schema_design, pipeline_design"
            },
            "dataset": {
                "type": "object",
                "description": "Dataset metadata (columns, size, etc.)",
                "additionalProperties": True
            }
        },
        "required": ["task"]
    }
)

EXECUTION_TOOL = Tool(
    name="execution",
    description="Execute tools, manage workflows, and run system actions safely",
    inputSchema={
        "type": "object",
        "properties": {
            "task": {
                "type": "string",
                "description": "Execution task or command"
            },
            "tool": {
                "type": "string",
                "description": "Tool: shell_execute, file_read, file_write, http_request, workflow_trigger, schedule_task"
            },
            "command": {
                "type": "string",
                "description": "Command or action to execute"
            }
        },
        "required": ["task"]
    }
)


@mcp_server.list_tools()
async def list_tools() -> list[Tool]:
    """List all available MCP tools."""
    return [
        ORCHESTRATOR_TOOL,
        PLANNER_TOOL,
        RESEARCH_TOOL,
        CODE_TOOL,
        DATA_TOOL,
        EXECUTION_TOOL
    ]


@mcp_server.call_tool()
async def call_tool(name: str, arguments: dict) -> Any:
    """Execute a tool call by routing to the appropriate agent."""
    logger.info(f"MCP Tool call: {name} with args: {arguments}")
    
    # Map tool names to agent URLs
    tool_map = {
        "orchestrator": ("orchestrator", "query"),
        "planner": ("planner", "task"),
        "research": ("research", "query"),
        "code": ("code", "task"),
        "data": ("data", "task"),
        "execution": ("execution", "task"),
    }
    
    if name not in tool_map:
        return TextContent(
            type="text",
            text=f"Unknown tool: {name}. Available tools: {', '.join(tool_map.keys())}"
        )
    
    agent_name, param_key = tool_map[name]
    agent_config = AGENTS.get(agent_name)
    
    if not agent_config:
        return TextContent(
            type="text",
            text=f"Agent configuration not found: {agent_name}"
        )
    
    try:
        # Extract the main parameter
        main_param = arguments.get(param_key)
        if not main_param:
            return TextContent(
                type="text",
                text=f"Error: '{param_key}' parameter is required for {name}"
            )
        
        # Build context from other arguments
        context = {k: v for k, v in arguments.items() if k != param_key}
        
        # Call the agent
        async with httpx.AsyncClient(timeout=120.0) as client:
            # For orchestrator, use different param names
            if agent_name == "orchestrator":
                request_data = {
                    "query": main_param,
                    "context": context
                }
            else:
                request_data = {
                    "task": main_param,
                    "context": context
                }
            
            response = await client.post(
                agent_config["url"],
                json=request_data
            )
            response.raise_for_status()
            result = response.json()
        
        if result.get("success"):
            return TextContent(
                type="text",
                text=f"**{agent_name.title()} Agent Result**\n\n{json.dumps(result.get('result', {}), indent=2)}"
            )
        else:
            return TextContent(
                type="text",
                text=f"{agent_name.title()} Agent Error: {result.get('error', 'Unknown error')}"
            )
    
    except Exception as e:
        logger.error(f"Tool call error: {e}", exc_info=True)
        return TextContent(
            type="text",
            text=f"Error calling {name} agent: {str(e)}"
        )


async def check_agent_health():
    """Check health of all agents."""
    logger.info("Checking agent health...")
    healthy = 0
    unhealthy = []
    
    for agent_name, config in AGENTS.items():
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"http://localhost:{config['port']}/health")
                if response.status_code == 200:
                    healthy += 1
                else:
                    unhealthy.append(agent_name)
        except:
            unhealthy.append(agent_name)
    
    logger.info(f"Agent Health: {healthy}/{len(AGENTS)} healthy")
    if unhealthy:
        logger.warning(f"Unhealthy agents: {', '.join(unhealthy)}")
    
    return healthy == len(AGENTS)


async def main():
    """Start the unified MCP server."""
    logger.info("=" * 60)
    logger.info("Starting AgentOS Unified MCP Server")
    logger.info("=" * 60)
    logger.info("Available agents/tools:")
    for agent, config in AGENTS.items():
        logger.info(f"  - {agent} (port {config['port']}): {config['description']}")
    logger.info("")
    
    # Check agent health
    all_healthy = await check_agent_health()
    
    if not all_healthy:
        logger.warning("Some agents are not running. Start them with: bash scripts/start-local.sh")
    
    logger.info("")
    logger.info("MCP Server ready. Waiting for tool calls from Claude/AI systems...")
    logger.info("=" * 60)
    
    async with mcp_server:
        await mcp_server.wait_for_shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
