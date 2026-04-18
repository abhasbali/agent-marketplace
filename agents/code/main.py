"""
Code Agent - Generates, debugs, explains, and reviews code.
Port: 8003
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

setup_logging("code-agent")
logger = logging.getLogger(__name__)

START_TIME = time.time()
AGENT_NAME = "code"
AGENT_VERSION = "1.0.0"
PORT = 8003

SYSTEM_PROMPT = """You are an expert software engineer with mastery across all major programming languages, frameworks, and paradigms. You write clean, efficient, well-documented, production-ready code.

Your capabilities:
1. Generate complete, working code for any task
2. Debug and fix code with clear explanations
3. Refactor and optimize existing code
4. Explain code line-by-line when needed
5. Review code for security, performance, and best practices
6. Write tests and documentation

Always respond in this JSON format:
{
  "action": "generate|debug|explain|refactor|review|test",
  "language": "detected or requested language",
  "code": "the actual code (properly escaped)",
  "explanation": "what the code does and key design decisions",
  "usage_example": "how to use or run this code",
  "dependencies": ["lib1", "lib2"],
  "complexity": "O(n) time, O(1) space",
  "potential_issues": ["issue 1", "issue 2"],
  "improvements": ["improvement 1", "improvement 2"],
  "tests": "unit test code if applicable"
}"""

TOOLS = {
    "code_generate": "Generate new code from description",
    "code_debug": "Find and fix bugs in existing code",
    "code_explain": "Explain code in plain English",
    "code_refactor": "Improve code quality and structure",
    "code_review": "Security and performance review",
    "code_test": "Generate unit tests",
    "syntax_check": "Validate syntax",
    "complexity_analyze": "Analyze time/space complexity",
}

app = FastAPI(
    title="Code Agent",
    description="Generates, debugs, and reviews code in any language",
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
        name="Code Agent",
        description="Expert software engineer that generates, debugs, refactors, and reviews production-ready code in any language or framework.",
        tools=list(TOOLS.keys()),
        endpoint="/agent/code",
        auth_required=True,
        capabilities=["code generation", "debugging", "code review", "refactoring", "test generation", "documentation"],
    )


@app.post("/run", response_model=AgentResponse)
async def run(request: AgentRequest, http_request: Request):
    start = time.time()
    logger.info(f"Code task: {request.task[:100]}")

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

        language = request.context.get("language", "auto-detect")
        action = request.context.get("action", "generate")
        existing_code = request.context.get("existing_code", "")

        prompt = f"Task: {request.task}\n"
        if language != "auto-detect":
            prompt += f"Language: {language}\n"
        prompt += f"Action: {action}\n"
        if existing_code:
            prompt += f"\nExisting Code:\n```\n{existing_code}\n```\n"
        prompt += "\nProvide the solution in the required JSON format."

        result = await llm.generate_json(prompt, system_prompt=SYSTEM_PROMPT, temperature=0.2)
        duration = (time.time() - start) * 1000

        logger.info(
            f"Code task complete | action={result.get('action')} | "
            f"language={result.get('language')}"
        )

        response = AgentResponse(
            success=True,
            agent_name=AGENT_NAME,
            task=request.task,
            result=result,
            metadata={
                "action": result.get("action"),
                "language": result.get("language"),
                "tools_available": list(TOOLS.keys()),
            },
            duration_ms=duration,
        )

        # Include skill card and tools if using API key
        if api_key_info:
            response.skill_card = AgentCard(
                name="Code Agent",
                description="Expert software engineer that generates, debugs, refactors, and reviews production-ready code in any language or framework.",
                tools=list(TOOLS.keys()),
                endpoint="/run",
                auth_required=True,
                capabilities=["code generation", "debugging", "code review", "refactoring", "test generation", "documentation"],
            )

        return response
    except Exception as e:
        logger.error(f"Code agent error: {e}")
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
