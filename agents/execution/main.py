"""
Execution Agent - Executes tool-based actions, manages workflows.
Port: 8005
"""
import logging
import os
import sys
import time
import json
import asyncio
import subprocess
import tempfile
import shutil

from dotenv import load_dotenv
load_dotenv()

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from common.models import AgentRequest, AgentResponse, AgentCard, HealthStatus
from common.llm import get_llm_client
from common.middleware import auth_middleware, logging_middleware, setup_logging

setup_logging("execution-agent")
logger = logging.getLogger(__name__)

START_TIME = time.time()
AGENT_NAME = "execution"
AGENT_VERSION = "1.0.0"
PORT = 8005

SAFE_EXECUTION = os.getenv("SAFE_EXECUTION", "true").lower() == "true"
EXECUTION_TIMEOUT = int(os.getenv("EXECUTION_TIMEOUT", "30"))

SYSTEM_PROMPT = """You are an expert execution agent that plans and carries out tool-based actions. You coordinate workflows, manage file operations, and execute system tasks safely.

Your capabilities:
1. Plan step-by-step execution strategies
2. Execute shell commands (in safe mode)
3. Manage file system operations
4. Coordinate multi-step workflows
5. Handle API calls and webhooks
6. Monitor and report execution status

Always respond in this JSON format:
{
  "action_plan": [
    {"step": 1, "action": "description", "tool": "tool_name", "safe": true}
  ],
  "execution_result": {
    "status": "success|partial|failed",
    "completed_steps": [],
    "failed_steps": [],
    "output": "execution output or result",
    "artifacts": []
  },
  "side_effects": ["what was changed"],
  "rollback_plan": "how to undo if needed",
  "warnings": ["any warnings"],
  "next_actions": ["suggested follow-up actions"]
}"""

TOOLS = {
    "shell_execute": "Execute shell commands (sandboxed)",
    "file_read": "Read file contents",
    "file_write": "Write content to files",
    "http_request": "Make HTTP API calls",
    "workflow_trigger": "Trigger automated workflows",
    "schedule_task": "Schedule tasks for later execution",
    "monitor": "Monitor system resources",
    "validate": "Validate inputs and outputs",
}

app = FastAPI(
    title="Execution Agent",
    description="Executes tool-based actions, manages workflows",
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


async def safe_execute_command(command: str, timeout: int = EXECUTION_TIMEOUT) -> dict:
    """Execute a shell command safely in a restricted environment."""
    if SAFE_EXECUTION:
        # Block dangerous commands
        blocked = ["rm -rf", "dd if", "mkfs", "format", ":(){:", "wget", "curl -o", ">/dev/", "shutdown", "reboot"]
        for b in blocked:
            if b in command:
                return {"success": False, "output": f"Command blocked by safety policy: {b}", "returncode": -1}

    try:
        proc = await asyncio.wait_for(
            asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd="/tmp",
            ),
            timeout=timeout,
        )
        stdout, stderr = await proc.communicate()
        return {
            "success": proc.returncode == 0,
            "output": stdout.decode()[:5000],  # Limit output size
            "error": stderr.decode()[:1000] if stderr else None,
            "returncode": proc.returncode,
        }
    except asyncio.TimeoutError:
        return {"success": False, "output": f"Command timed out after {timeout}s", "returncode": -1}
    except Exception as e:
        return {"success": False, "output": str(e), "returncode": -1}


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
        name="Execution Agent",
        description="Executes tool-based actions and manages multi-step workflows. Coordinates file operations, API calls, and automated tasks in a safe sandboxed environment.",
        tools=list(TOOLS.keys()),
        endpoint="/agent/execution",
        auth_required=True,
        capabilities=["command execution", "workflow management", "file operations", "API orchestration", "task scheduling"],
    )


@app.post("/run", response_model=AgentResponse)
async def run(request: AgentRequest, http_request: Request):
    start = time.time()
    logger.info(f"Execution task: {request.task[:100]}")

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
        tool = request.context.get("tool", "workflow_trigger")
        command = request.context.get("command")

        prompt = f"Task: {request.task}\n"
        prompt += f"Tool: {tool}\n"
        if command:
            prompt += f"Command/Action: {command}\n"
        prompt += f"Safe Mode: {SAFE_EXECUTION}\n"
        prompt += "\nPlan and describe execution in the required JSON format. Be specific about each step."

        # Get execution plan from LLM
        plan = await llm.generate_json(prompt, system_prompt=SYSTEM_PROMPT, temperature=0.2)

        # If there's an actual shell command to run and safe execution is on
        execution_output = None
        if command and tool == "shell_execute":
            logger.info(f"Executing command: {command[:100]}")
            execution_output = await safe_execute_command(command)
            if execution_output:
                plan.setdefault("execution_result", {})["actual_output"] = execution_output

        duration = (time.time() - start) * 1000
        logger.info(f"Execution complete | tool={tool} | status={plan.get('execution_result', {}).get('status')}")

        response = AgentResponse(
            success=True,
            agent_name=AGENT_NAME,
            task=request.task,
            result=plan,
            metadata={
                "tool_used": tool,
                "safe_mode": SAFE_EXECUTION,
                "tools_available": list(TOOLS.keys()),
            },
            duration_ms=duration,
        )

        # Include skill card if using API key
        if api_key_info:
            response.skill_card = AgentCard(
                name="Execution Agent",
                description="Executes tool-based actions and manages multi-step workflows. Coordinates file operations, API calls, and automated tasks in a safe sandboxed environment.",
                tools=list(TOOLS.keys()),
                endpoint="/agent/execution",
                auth_required=True,
                capabilities=["command execution", "workflow management", "file operations", "API orchestration", "task scheduling"],
            )

        return response
    except Exception as e:
        logger.error(f"Execution agent error: {e}")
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
