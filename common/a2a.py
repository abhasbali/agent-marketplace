"""
Agent-to-Agent (A2A) communication protocol.
Handles inter-agent HTTP calls with retry, timeout, and auth.
"""
import asyncio
import httpx
import logging
import os
import time
from typing import Any, Dict, Optional

from common.models import A2AMessage, AgentRequest, AgentResponse

logger = logging.getLogger(__name__)

AGENT_TIMEOUT = int(os.getenv("AGENT_TIMEOUT", "60"))
AGENT_MAX_RETRIES = int(os.getenv("AGENT_MAX_RETRIES", "3"))
INTERNAL_AGENT_SECRET = os.getenv("INTERNAL_AGENT_SECRET", "change-this-secret-key")

# Agent registry - maps agent names to their base URLs
AGENT_REGISTRY: Dict[str, str] = {
    "planner": os.getenv("PLANNER_URL", "http://localhost:8001"),
    "research": os.getenv("RESEARCH_URL", "http://localhost:8002"),
    "code": os.getenv("CODE_URL", "http://localhost:8003"),
    "data": os.getenv("DATA_URL", "http://localhost:8004"),
    "execution": os.getenv("EXECUTION_URL", "http://localhost:8005"),
}


class A2AClient:
    """Client for agent-to-agent communication."""

    def __init__(self, from_agent: str):
        self.from_agent = from_agent
        self._client: Optional[httpx.AsyncClient] = None

    def _get_headers(self) -> Dict[str, str]:
        return {
            "X-Agent-Secret": INTERNAL_AGENT_SECRET,
            "X-From-Agent": self.from_agent,
            "Content-Type": "application/json",
        }

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(AGENT_TIMEOUT),
                headers=self._get_headers(),
            )
        return self._client

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def call_agent(
        self,
        to_agent: str,
        task: str,
        context: Dict[str, Any] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> AgentResponse:
        """Send a task to another agent via A2A protocol."""
        context = context or {}
        base_url = AGENT_REGISTRY.get(to_agent)
        if not base_url:
            raise ValueError(f"Unknown agent: {to_agent}")

        message = A2AMessage(
            from_agent=self.from_agent,
            to_agent=to_agent,
            task=task,
            context=context,
        )

        payload = AgentRequest(
            task=task,
            context={
                **context,
                "_a2a": message.model_dump(),
            },
            session_id=session_id,
            user_id=user_id,
        ).model_dump()

        for attempt in range(AGENT_MAX_RETRIES):
            try:
                client = await self._get_client()
                start = time.time()
                response = await client.post(f"{base_url}/run", json=payload)
                response.raise_for_status()
                duration = (time.time() - start) * 1000
                logger.info(
                    f"A2A: {self.from_agent} → {to_agent} | {task[:50]} | {duration:.0f}ms"
                )
                data = response.json()
                return AgentResponse(**data)
            except httpx.HTTPStatusError as e:
                logger.error(f"A2A HTTP error to {to_agent} (attempt {attempt+1}): {e}")
                if attempt == AGENT_MAX_RETRIES - 1:
                    return AgentResponse(
                        success=False,
                        agent_name=to_agent,
                        task=task,
                        result=None,
                        error=f"HTTP {e.response.status_code}: {str(e)}",
                    )
                await asyncio.sleep(2 ** attempt)
            except httpx.ConnectError as e:
                logger.error(f"A2A connection error to {to_agent} (attempt {attempt+1}): {e}")
                if attempt == AGENT_MAX_RETRIES - 1:
                    return AgentResponse(
                        success=False,
                        agent_name=to_agent,
                        task=task,
                        result=None,
                        error=f"Connection failed: Agent {to_agent} unreachable",
                    )
                await asyncio.sleep(2 ** attempt)
            except Exception as e:
                logger.error(f"A2A error to {to_agent} (attempt {attempt+1}): {e}")
                if attempt == AGENT_MAX_RETRIES - 1:
                    return AgentResponse(
                        success=False,
                        agent_name=to_agent,
                        task=task,
                        result=None,
                        error=str(e),
                    )
                await asyncio.sleep(2 ** attempt)

    async def call_agents_parallel(
        self,
        tasks: list[Dict[str, Any]],
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> list[AgentResponse]:
        """Call multiple agents in parallel."""
        coros = [
            self.call_agent(
                to_agent=t["agent"],
                task=t["task"],
                context=t.get("context", {}),
                session_id=session_id,
                user_id=user_id,
            )
            for t in tasks
        ]
        results = await asyncio.gather(*coros, return_exceptions=True)
        responses = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                responses.append(
                    AgentResponse(
                        success=False,
                        agent_name=tasks[i]["agent"],
                        task=tasks[i]["task"],
                        result=None,
                        error=str(result),
                    )
                )
            else:
                responses.append(result)
        return responses
