"""
Planner Agent - Decomposes complex tasks into structured subtasks.
Port: 8001
"""
import logging
import os
import sys
import time
import json

from dotenv import load_dotenv
load_dotenv()

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from common.models import AgentRequest, AgentResponse, AgentCard, HealthStatus
from common.llm import get_llm_client
from common.middleware import auth_middleware, logging_middleware, setup_logging

setup_logging("planner-agent")
logger = logging.getLogger(__name__)

START_TIME = time.time()
AGENT_NAME = "planner"
AGENT_VERSION = "1.0.0"
PORT = 8001

SYSTEM_PROMPT = """You are an AI task planner. Your job is to break down complex user requests into specific, actionable subtasks for specialized agents.

Available agents:
- research: Find and summarize information on any topic
- code: Generate, debug, or explain code
- data: Analyze datasets and generate insights
- execution: Run tools and execute actions

For the user's request, create a detailed JSON plan with:
- "goal": What the user wants to accomplish
- "complexity": "low", "medium", or "high"
- "estimated_steps": Number of subtasks
- "subtasks": Array of tasks with id, agent name, task description, dependencies, if parallel, priority
- "execution_strategy": "sequential", "parallel", or "hybrid"
- "notes": Any important considerations

IMPORTANT: Generate a NEW plan specific to the user's request. Do NOT use template examples. Make the plan detailed and realistic."""

app = FastAPI(
    title="Planner Agent",
    description="Decomposes complex tasks into structured subtasks",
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
        name="Planner Agent",
        description="Decomposes complex user requests into structured subtasks and assigns them to specialized agents. The brain behind multi-step task execution.",
        tools=["task_decomposition", "agent_routing", "dependency_mapping", "complexity_analysis"],
        endpoint=f"/agent/planner",
        auth_required=True,
        capabilities=["task planning", "workflow design", "agent orchestration", "dependency analysis"],
    )


@app.post("/run", response_model=AgentResponse)
async def run(request: AgentRequest, http_request: Request):
    start = time.time()
    logger.info(f"Planner received task: {request.task[:100]}")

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
        prompt = f"""User Request: {request.task}

Additional Context: {json.dumps(request.context, indent=2) if request.context else "None"}

Decompose this into actionable subtasks for the available agents."""

        plan = await llm.generate_json(prompt, system_prompt=SYSTEM_PROMPT, temperature=0.3)
        duration = (time.time() - start) * 1000

        logger.info(f"Plan created: {plan.get('estimated_steps', '?')} steps, strategy={plan.get('execution_strategy')}")

        response = AgentResponse(
            success=True,
            agent_name=AGENT_NAME,
            task=request.task,
            result=plan,
            metadata={"complexity": plan.get("complexity"), "strategy": plan.get("execution_strategy")},
            duration_ms=duration,
        )

        # Include skill card if using API key
        if api_key_info:
            response.skill_card = AgentCard(
                name="Planner Agent",
                description="Decomposes complex user requests into structured subtasks and assigns them to specialized agents. The brain behind multi-step task execution.",
                tools=["task_decomposition", "agent_routing", "dependency_mapping", "complexity_analysis"],
                endpoint=f"/agent/planner",
                auth_required=True,
                capabilities=["task planning", "workflow design", "agent orchestration", "dependency analysis"],
            )

        return response
    except Exception as e:
        logger.error(f"Planner error: {e}")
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
