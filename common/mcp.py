"""
MCP (Model Context Protocol) helper module for exposing agents as tools.
Allows Claude, ChatGPT, and other AI systems to use agents as native tools.
"""
import json
import logging
import httpx
from typing import Any, Dict, List, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class AgentToolInput(Enum):
    """Schema property types for MCP tool inputs."""
    STRING = "string"
    NUMBER = "number"
    BOOLEAN = "boolean"
    OBJECT = "object"
    ARRAY = "array"


def create_mcp_tool(
    name: str,
    description: str,
    agent_name: str,
    agent_endpoint: str,
    required_params: List[str] = None,
    optional_params: Dict[str, Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Create an MCP Tool definition for an agent.
    
    Args:
        name: Tool name (e.g., "research_analyzer")
        description: What the tool does
        agent_name: Agent name (e.g., "research")
        agent_endpoint: Agent endpoint (e.g., "http://localhost:8002/run")
        required_params: List of required parameter names
        optional_params: Dict of optional params with {param_name: {description, type}}
    
    Returns:
        MCP Tool definition dictionary
    """
    required_params = required_params or ["task"]
    optional_params = optional_params or {}
    
    properties = {
        "task": {
            "type": "string",
            "description": "The task/question for the agent"
        }
    }
    
    # Add optional context parameters
    properties["context"] = {
        "type": "object",
        "description": "Optional context dict with agent-specific parameters",
        "additionalProperties": True
    }
    
    # Add agent-specific optional parameters
    for param_name, param_details in optional_params.items():
        if param_name not in properties:
            properties[param_name] = {
                "type": param_details.get("type", "string"),
                "description": param_details.get("description", "")
            }
    
    return {
        "type": "object",
        "name": name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": properties,
            "required": required_params
        }
    }


async def call_agent_tool(
    agent_endpoint: str,
    task: str,
    context: Optional[Dict[str, Any]] = None,
    timeout: int = 60,
) -> Dict[str, Any]:
    """
    Call an agent endpoint via HTTP and return the result.
    
    Args:
        agent_endpoint: Full HTTP endpoint (e.g., "http://localhost:8001/run")
        task: The task description
        context: Optional context dict
        timeout: Request timeout in seconds
    
    Returns:
        Agent response dict with success, result, error, etc.
    """
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                agent_endpoint,
                json={
                    "task": task,
                    "context": context or {}
                }
            )
            response.raise_for_status()
            return response.json()
    except httpx.HTTPError as e:
        logger.error(f"Agent call failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "result": None
        }
    except Exception as e:
        logger.error(f"Unexpected error calling agent: {e}")
        return {
            "success": False,
            "error": str(e),
            "result": None
        }


def format_mcp_tool_result(
    success: bool,
    result: Any,
    agent_name: str,
    error: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Format agent response as MCP ToolResult.
    
    Args:
        success: Whether the agent call succeeded
        result: The result from the agent
        agent_name: Name of the agent
        error: Optional error message
    
    Returns:
        MCP-formatted tool result
    """
    if success:
        return {
            "type": "text",
            "text": f"**{agent_name.title()} Agent Result**\n\n{json.dumps(result, indent=2)}"
        }
    else:
        return {
            "type": "text",
            "text": f"Error from {agent_name} agent: {error or 'Unknown error'}"
        }


def build_agent_mcp_tools(
    agent_configs: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Build MCP tool definitions for multiple agents.
    
    Args:
        agent_configs: List of agent config dicts with name, endpoint, description, etc.
    
    Returns:
        List of MCP Tool definitions
    """
    tools = []
    for config in agent_configs:
        tool = create_mcp_tool(
            name=config.get("mcp_name", config["name"]),
            description=config.get("description", f"Call the {config['name']} agent"),
            agent_name=config["name"],
            agent_endpoint=config["endpoint"],
            required_params=config.get("required_params", ["task"]),
            optional_params=config.get("optional_params", {})
        )
        tools.append(tool)
    
    return tools
