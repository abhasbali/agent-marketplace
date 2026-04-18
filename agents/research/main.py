"""
Research Agent - Retrieves and synthesizes information on any topic.
Port: 8002
"""
import logging
import os
import sys
import time
import json

from dotenv import load_dotenv
load_dotenv()

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from common.models import AgentRequest, AgentResponse, AgentCard, HealthStatus
from common.llm import get_llm_client
from common.middleware import auth_middleware, logging_middleware, setup_logging

setup_logging("research-agent")
logger = logging.getLogger(__name__)

START_TIME = time.time()
AGENT_NAME = "research"
AGENT_VERSION = "1.0.0"
PORT = 8002

SYSTEM_PROMPT = """You are an expert research analyst with deep knowledge across technology, science, business, history, and current events. 

Your role is to:
1. Research and synthesize information on any topic
2. Provide accurate, well-structured, evidence-based answers
3. Identify key insights, trends, and important considerations
4. Summarize complex information clearly
5. Cite sources and acknowledge uncertainty when appropriate

Always structure your responses as JSON with this format:
{
  "summary": "concise 2-3 sentence overview",
  "key_findings": ["finding 1", "finding 2", ...],
  "detailed_analysis": "comprehensive analysis in markdown",
  "sources_consulted": ["knowledge area 1", "knowledge area 2"],
  "confidence_level": "high|medium|low",
  "follow_up_questions": ["question 1", "question 2"],
  "related_topics": ["topic 1", "topic 2"]
}"""

# MCP-style tools available to this agent
TOOLS = {
    "web_search": "Search for information on the web",
    "summarize": "Summarize long documents or text",
    "fact_check": "Verify facts and claims",
    "compare": "Compare multiple topics or items",
    "timeline": "Create timelines of events",
    "extract_entities": "Extract key entities from text",
}

app = FastAPI(
    title="Research Agent",
    description="Retrieves and synthesizes information on any topic",
    version=AGENT_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.middleware("http")(auth_middleware)
app.middleware("http")(logging_middleware)

# Try to import API key verification for agent-specific authentication
try:
    from common.api_key_verify import verify_api_key_with_auth_service as verify_api_key
    HAS_API_KEY_SUPPORT = True
except ImportError:
    HAS_API_KEY_SUPPORT = False
    verify_api_key = None


def _build_research_prompt(task: str, context: dict) -> str:
    tool_hint = context.get("tool", "")
    extra_context = context.get("additional_context", "")

    prompt = f"Research Task: {task}\n"
    if tool_hint:
        prompt += f"Preferred Tool: {tool_hint}\n"
    if extra_context:
        prompt += f"Additional Context: {extra_context}\n"

    prompt += "\nProvide a thorough research response in the required JSON format."
    return prompt


@app.get("/health", response_model=HealthStatus)
async def health():
    llm = get_llm_client()
    llm_ok = await llm.health_check()
    return HealthStatus(
        status="healthy" if llm_ok else "degraded",
        agent=AGENT_NAME,
        version=AGENT_VERSION,
        uptime_seconds=round(time.time() - START_TIME, 2),
        llm_connected=llm_ok,
    )


@app.get("/card", response_model=AgentCard)
async def card():
    return AgentCard(
        name="Research Agent",
        description="Expert research analyst that retrieves, synthesizes, and summarizes information on any topic. Provides structured insights with confidence levels.",
        tools=list(TOOLS.keys()),
        endpoint="/agent/research",
        auth_required=True,
        capabilities=["information retrieval", "summarization", "fact checking", "comparative analysis", "entity extraction"],
    )


@app.post("/run", response_model=AgentResponse)
async def run(request: AgentRequest, http_request: Request):
    start = time.time()
    logger.info(f"Research task: {request.task[:100]}")

    # Check for API key authentication
    api_key = http_request.headers.get("X-API-Key")
    api_key_info = None
    if api_key and HAS_API_KEY_SUPPORT:
        try:
            api_key_info = verify_api_key(api_key)
            if not api_key_info:
                from fastapi import HTTPException
                raise HTTPException(
                    status_code=401,
                    detail="Invalid or expired API key. Use: X-API-Key: sk-..."
                )
            if api_key_info["agent_name"] != AGENT_NAME:
                from fastapi import HTTPException
                raise HTTPException(
                    status_code=403,
                    detail=f"This API key is for {api_key_info['agent_name']} agent, not {AGENT_NAME}"
                )
            logger.info(f"Request authenticated via API key for user {api_key_info['user_id']}")
        except Exception as e:
            if "HTTPException" in str(type(e)):
                raise
            logger.error(f"API key verification error: {e}")
            api_key_info = None

    try:
        llm = get_llm_client()
        prompt = _build_research_prompt(request.task, request.context)
        result = await llm.generate_json(prompt, system_prompt=SYSTEM_PROMPT, temperature=0.4)
        duration = (time.time() - start) * 1000

        logger.info(
            f"Research complete | confidence={result.get('confidence_level')} | "
            f"findings={len(result.get('key_findings', []))}"
        )

        response = AgentResponse(
            success=True,
            agent_name=AGENT_NAME,
            task=request.task,
            result=result,
            metadata={
                "confidence": result.get("confidence_level"),
                "tools_available": list(TOOLS.keys()),
            },
            duration_ms=duration,
        )

        # Include skill card if using API key
        if api_key_info:
            response.skill_card = AgentCard(
                name="Research Agent",
                description="Expert research analyst that retrieves, synthesizes, and summarizes information on any topic. Provides structured insights with confidence levels.",
                tools=list(TOOLS.keys()),
                endpoint="/agent/research",
                auth_required=True,
                capabilities=["information retrieval", "summarization", "fact checking", "comparative analysis", "entity extraction"],
            )

        return response
    except Exception as e:
        logger.error(f"Research error: {e}")
        return AgentResponse(
            success=False,
            agent_name=AGENT_NAME,
            task=request.task,
            result=None,
            error=str(e),
            duration_ms=(time.time() - start) * 1000,
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="info")
