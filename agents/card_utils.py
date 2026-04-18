"""
Agent response utilities - helps agents include skill cards and tool cards in responses.
"""
from common.models import AgentCard, ToolCard, AgentResponse
from typing import Dict, List, Any, Optional
import json


def build_agent_metadata(
    agent_name: str,
    description: str,
    tools_list: List[str],
    endpoint: str,
    capabilities: List[str],
    include_cards: bool = False,
) -> tuple[AgentCard, List[ToolCard]]:
    """
    Build skill card and tool cards for an agent.
    
    Args:
        agent_name: Name of the agent
        description: Agent description
        tools_list: List of tool names
        endpoint: Agent endpoint (e.g., "/agent/code")
        capabilities: List of capabilities
        include_cards: Whether to build detailed tool cards
    
    Returns:
        Tuple of (skill_card, [tool_cards])
    """
    skill_card = AgentCard(
        name=f"{agent_name.title()} Agent",
        description=description,
        tools=tools_list,
        endpoint=endpoint,
        auth_required=True,
        version="1.0.0",
        status="active",
        capabilities=capabilities,
    )
    
    tool_cards = []
    if include_cards:
        for tool_name in tools_list:
            tool_card = ToolCard(
                name=tool_name,
                description=f"{tool_name} tool for {agent_name} agent",
                category=agent_name,
            )
            tool_cards.append(tool_card)
    
    return skill_card, tool_cards


def add_cards_to_response(
    response: AgentResponse,
    skill_card: AgentCard,
    tool_cards: Optional[List[ToolCard]] = None,
) -> AgentResponse:
    """
    Add skill card and tool cards to agent response.
    
    Args:
        response: Agent response object
        skill_card: Agent's skill card
        tool_cards: Optional list of tool cards
    
    Returns:
        Updated response with cards
    """
    response.skill_card = skill_card
    if tool_cards:
        response.tools = tool_cards
    
    return response
