"""
Orchestrator Agent - Central coordination brain.
Receives user queries, decomposes via Planner, executes via other agents,
aggregates and returns final response.
Port: 8010
"""
import asyncio
import logging
import os
import sys
import time
import json
import uuid

from dotenv import load_dotenv
load_dotenv()

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from common.models import (
    AgentRequest, AgentResponse, AgentCard, HealthStatus,
    OrchestratorRequest, OrchestratorResponse,
)
from common.llm import get_llm_client
from common.a2a import A2AClient
from common.middleware import auth_middleware, logging_middleware, setup_logging
from common.api_keys import generate_api_key, validate_api_key, list_api_keys, revoke_api_key

setup_logging("orchestrator")
logger = logging.getLogger(__name__)

START_TIME = time.time()
AGENT_NAME = "orchestrator"
AGENT_VERSION = "1.0.0"
PORT = 8010

SYNTHESIS_PROMPT = """You are a master orchestrator synthesizing results from multiple specialized AI agents into a final, coherent response for the user.

You receive:
1. The original user query
2. Results from various specialized agents (planner, research, code, data, execution)

Your job:
- Synthesize all agent outputs into ONE clear, comprehensive, helpful response
- Resolve any contradictions between agents
- Format the response appropriately for the query type
- Highlight key insights and actionable items
- Be concise but complete

Respond in this JSON format:
{
  "final_answer": "The complete, well-formatted answer to the user's query",
  "key_points": ["point 1", "point 2", ...],
  "agent_contributions": {"agent_name": "what they contributed"},
  "confidence": "high|medium|low",
  "caveats": ["any important limitations or warnings"],
  "suggested_next_steps": ["step 1", "step 2"]
}"""

app = FastAPI(
    title="Orchestrator",
    description="Central coordination brain - decomposes, delegates, and synthesizes",
    version=AGENT_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.middleware("http")(auth_middleware)
app.middleware("http")(logging_middleware)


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
        name="Orchestrator",
        description="Central coordination brain that receives user queries, decomposes tasks via the Planner, delegates to specialized agents, and synthesizes comprehensive responses.",
        tools=["task_decomposition", "agent_delegation", "result_synthesis", "parallel_execution"],
        endpoint="/orchestrator",
        auth_required=True,
        capabilities=["multi-agent coordination", "task planning", "result synthesis", "parallel execution"],
    )


@app.post("/run", response_model=OrchestratorResponse)
async def orchestrate(request: OrchestratorRequest, http_request: Request):
    """Main orchestration endpoint."""
    overall_start = time.time()
    session_id = request.session_id or str(uuid.uuid4())
    steps_taken = []
    agents_used = []

    logger.info(f"[{session_id}] Orchestrating: {request.query[:100]}")

    a2a = A2AClient(from_agent=AGENT_NAME)
    llm = get_llm_client()

    try:
        # Step 1: Ask Planner to decompose the task
        logger.info(f"[{session_id}] Step 1: Planning...")
        plan_start = time.time()
        plan_response = await a2a.call_agent(
            to_agent="planner",
            task=request.query,
            context=request.context,
            session_id=session_id,
        )
        plan_duration = (time.time() - plan_start) * 1000
        steps_taken.append({
            "step": 1,
            "agent": "planner",
            "task": "Decompose user query",
            "success": plan_response.success,
            "duration_ms": plan_duration,
        })
        agents_used.append("planner")

        if not plan_response.success or not plan_response.result:
            logger.warning(f"[{session_id}] Planning failed, falling back to direct execution")
            plan = {
                "subtasks": [{"id": 1, "agent": "research", "task": request.query, "parallel": False}],
                "execution_strategy": "sequential",
            }
        else:
            plan = plan_response.result

        subtasks = plan.get("subtasks", [])
        execution_strategy = plan.get("execution_strategy", "sequential")
        logger.info(f"[{session_id}] Plan: {len(subtasks)} subtasks, strategy={execution_strategy}")

        # Step 2: Execute subtasks
        agent_results = {}

        if execution_strategy == "parallel" or request.parallel:
            # Execute all tasks in parallel
            logger.info(f"[{session_id}] Executing {len(subtasks)} tasks in PARALLEL")
            parallel_tasks = [
                {"agent": st["agent"], "task": st["task"], "context": request.context}
                for st in subtasks
                if st.get("agent") in ["research", "code", "data", "execution"]
            ]
            if parallel_tasks:
                parallel_start = time.time()
                results = await a2a.call_agents_parallel(
                    tasks=parallel_tasks,
                    session_id=session_id,
                )
                for i, result in enumerate(results):
                    agent_name = parallel_tasks[i]["agent"]
                    agent_results[agent_name] = result
                    agents_used.append(agent_name)
                    steps_taken.append({
                        "step": i + 2,
                        "agent": agent_name,
                        "task": parallel_tasks[i]["task"],
                        "success": result.success,
                        "duration_ms": (time.time() - parallel_start) * 1000,
                    })
        else:
            # Execute sequentially, respecting dependencies
            step_num = 2
            completed_results = {}

            for subtask in subtasks:
                agent = subtask.get("agent")
                if agent not in ["research", "code", "data", "execution", "planner"]:
                    logger.warning(f"[{session_id}] Unknown agent {agent}, skipping")
                    continue

                # Check dependencies
                depends_on = subtask.get("depends_on", [])
                dep_context = {}
                for dep_id in depends_on:
                    dep_result = completed_results.get(dep_id)
                    if dep_result:
                        dep_context[f"dep_{dep_id}"] = dep_result.result

                task_context = {**request.context, **dep_context}
                logger.info(f"[{session_id}] Step {step_num}: Running {agent}: {subtask['task'][:60]}")
                task_start = time.time()

                result = await a2a.call_agent(
                    to_agent=agent,
                    task=subtask["task"],
                    context=task_context,
                    session_id=session_id,
                )
                task_duration = (time.time() - task_start) * 1000
                agent_results[agent] = result
                completed_results[subtask["id"]] = result
                agents_used.append(agent)

                steps_taken.append({
                    "step": step_num,
                    "agent": agent,
                    "task": subtask["task"][:80],
                    "success": result.success,
                    "duration_ms": task_duration,
                })
                step_num += 1

        # Step 3: Synthesize results
        logger.info(f"[{session_id}] Step 3: Synthesizing results from {len(agent_results)} agents")
        synthesis_start = time.time()

        results_summary = {}
        for agent, resp in agent_results.items():
            results_summary[agent] = {
                "success": resp.success,
                "result": resp.result,
                "error": resp.error,
            }

        synthesis_prompt = f"""Original Query: {request.query}

Agent Results:
{json.dumps(results_summary, indent=2)}

Execution Plan Summary:
- Strategy: {execution_strategy}
- Agents used: {list(agent_results.keys())}

Synthesize these results into a comprehensive, helpful response."""

        synthesis = await llm.generate_json(
            synthesis_prompt,
            system_prompt=SYNTHESIS_PROMPT,
            temperature=0.4,
        )
        synthesis_duration = (time.time() - synthesis_start) * 1000
        steps_taken.append({
            "step": len(steps_taken) + 1,
            "agent": "orchestrator (synthesis)",
            "task": "Synthesize and format final response",
            "success": True,
            "duration_ms": synthesis_duration,
        })

        total_duration = (time.time() - overall_start) * 1000
        logger.info(
            f"[{session_id}] Orchestration complete | "
            f"agents={len(set(agents_used))} | total={total_duration:.0f}ms"
        )

        final_answer = synthesis.get("final_answer", "Unable to generate final answer.")
        if not final_answer or final_answer == "Unable to generate final answer.":
            # Fallback: use first successful agent result
            for result in agent_results.values():
                if result.success and result.result:
                    if isinstance(result.result, dict):
                        final_answer = result.result.get("summary") or result.result.get("explanation") or str(result.result)
                    else:
                        final_answer = str(result.result)
                    break

        return OrchestratorResponse(
            success=True,
            query=request.query,
            final_answer=final_answer,
            steps_taken=steps_taken,
            agents_used=list(set(agents_used)),
            total_duration_ms=total_duration,
            session_id=session_id,
        )

    except Exception as e:
        total_duration = (time.time() - overall_start) * 1000
        logger.error(f"[{session_id}] Orchestration error: {e}", exc_info=True)
        return OrchestratorResponse(
            success=False,
            query=request.query,
            final_answer=f"Orchestration failed: {str(e)}",
            steps_taken=steps_taken,
            agents_used=agents_used,
            total_duration_ms=total_duration,
            session_id=session_id,
        )
    finally:
        await a2a.close()


@app.get("/agents/status")
async def agents_status():
    """Check status of all agents."""
    import httpx
    llm_provider = os.getenv("LLM_PROVIDER", "ollama").upper()
    agent_urls = {
        "planner": os.getenv("PLANNER_URL", "http://localhost:8001"),
        "research": os.getenv("RESEARCH_URL", "http://localhost:8002"),
        "code": os.getenv("CODE_URL", "http://localhost:8003"),
        "data": os.getenv("DATA_URL", "http://localhost:8004"),
        "execution": os.getenv("EXECUTION_URL", "http://localhost:8005"),
    }
    statuses = {"llm_provider": llm_provider}
    async with httpx.AsyncClient(timeout=5.0) as client:
        for name, url in agent_urls.items():
            try:
                r = await client.get(f"{url}/health")
                data = r.json()
                statuses[name] = {"status": data.get("status"), "llm": data.get("llm_connected")}
            except Exception as e:
                statuses[name] = {"status": "unreachable", "error": str(e)}
    return statuses


@app.get("/agents/cards")
async def agents_cards():
    """Get all agent cards for the marketplace."""
    import httpx
    agent_urls = {
        "planner": os.getenv("PLANNER_URL", "http://localhost:8001"),
        "research": os.getenv("RESEARCH_URL", "http://localhost:8002"),
        "code": os.getenv("CODE_URL", "http://localhost:8003"),
        "data": os.getenv("DATA_URL", "http://localhost:8004"),
        "execution": os.getenv("EXECUTION_URL", "http://localhost:8005"),
    }
    cards = []
    async with httpx.AsyncClient(timeout=5.0) as client:
        for name, url in agent_urls.items():
            try:
                r = await client.get(f"{url}/card")
                cards.append(r.json())
            except Exception as e:
                cards.append({"name": name, "error": str(e), "status": "unreachable"})
    return cards


# ─── PUBLIC ENDPOINTS (No auth required, but can use JWT) ───────────────────
@app.get("/agents/discover")
async def discover_agents():
    """
    Public endpoint to discover available agents.
    Can be used to display agent marketplace without authentication.
    Includes orchestrator itself as an option.
    """
    import httpx
    
    agent_urls = {
        "planner": os.getenv("PLANNER_URL", "http://localhost:8001"),
        "research": os.getenv("RESEARCH_URL", "http://localhost:8002"),
        "code": os.getenv("CODE_URL", "http://localhost:8003"),
        "data": os.getenv("DATA_URL", "http://localhost:8004"),
        "execution": os.getenv("EXECUTION_URL", "http://localhost:8005"),
    }
    
    cards = [
        {
            "name": "Orchestrator",
            "description": "Central coordination brain that receives user queries, decomposes tasks via the Planner, delegates to specialized agents, and synthesizes comprehensive responses.",
            "tools": ["task_decomposition", "agent_delegation", "result_synthesis", "parallel_execution"],
            "endpoint": "/orchestrator",
            "auth_required": False,  # Public access available
            "version": AGENT_VERSION,
            "status": "active",
            "capabilities": ["multi-agent coordination", "task planning", "result synthesis", "parallel execution"],
            "public_url": "/agents/public/orchestrator"
        }
    ]
    
    async with httpx.AsyncClient(timeout=5.0) as client:
        for name, url in agent_urls.items():
            try:
                r = await client.get(f"{url}/card")
                card = r.json()
                card["public_url"] = f"/agents/public/{name}"
                cards.append(card)
            except Exception as e:
                logger.debug(f"Could not fetch card from {name}: {e}")
    
    return {
        "agents": cards,
        "total": len(cards),
        "public_access_enabled": os.getenv("PUBLIC_AGENT_ACCESS", "true").lower() == "true"
    }


@app.post("/agents/public/orchestrator")
async def public_orchestrator(request: OrchestratorRequest):
    """
    Public endpoint to access the Orchestrator without authentication.
    Can optionally use JWT token for tracking and rate limiting.
    Useful for sharing agent capabilities via public URLs.
    """
    session_id = request.session_id or str(uuid.uuid4())
    logger.info(f"[PUBLIC] Orchestration request: {request.query[:100]}... (session={session_id})")
    
    # Call the regular orchestrator endpoint with auth_required=False treatment
    return await orchestrate(request, None)


@app.get("/agents/public/orchestrator/health")
async def public_orchestrator_health():
    """Health check for public orchestrator access."""
    return {
        "status": "available",
        "public_access": True,
        "authentication_required": False,
        "endpoint": "/agents/public/orchestrator"
    }


@app.get("/agents/public/token")
async def generate_public_token(agent: str = "orchestrator", hours: int = 24):
    """
    Generate a public access token for sharing an agent via URL.
    Example: /agents/public/token?agent=orchestrator&hours=24
    
    Returns a token that can be used in URL:
    https://your-domain/agent/orchestrator?token=TOKEN_HERE
    """
    if not os.getenv("PUBLIC_AGENT_ACCESS", "true").lower() == "true":
        raise HTTPException(status_code=403, detail="Public token generation is disabled")
    
    from auth_service.jwt_handler import create_access_token
    
    # Create a special public token with limited scope
    token_data = {
        "sub": f"public_{agent}",
        "agent": agent,
        "public": True,
        "scope": "agent_access"
    }
    
    try:
        token = create_access_token(
            data=token_data,
            expires_delta_minutes=int(hours * 60)
        )
        return {
            "token": token,
            "agent": agent,
            "public_url": f"https://your-domain/agent/{agent}?token={token}",
            "expires_in_hours": hours,
            "created_at": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Token generation failed: {str(e)}")


@app.post("/agents/public/access")
async def public_agent_access(request: Request):
    """
    Generic public agent access endpoint.
    Allows public access with optional token for tracking.
    
    Body:
    {
      "agent": "orchestrator",  # Agent to access
      "query": "Your question here",  # For orchestrator
      "task": "Task description"  # For other agents
    }
    """
    try:
        data = await request.json()
        agent_name = data.get("agent", "orchestrator").lower()
        
        logger.info(f"[PUBLIC] Access request for agent: {agent_name}")
        
        if agent_name == "orchestrator":
            # Delegate to orchestrator
            orchestrator_request = OrchestratorRequest(
                query=data.get("query", data.get("task", "What can you help me with?")),
                context=data.get("context", {}),
                parallel=data.get("parallel", False)
            )
            return await orchestrate(orchestrator_request, request)
        else:
            raise HTTPException(status_code=400, detail=f"Unknown agent: {agent_name}")
    
    except Exception as e:
        logger.error(f"Public access error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/execute")
async def api_execute(request: Request):
    """
    Simple public API to execute any agent with API Key validation.
    
    Usage:
      curl -X POST http://localhost:8010/api/execute \
        -H "Content-Type: application/json" \
        -H "X-API-Key: sk_your_key_here" \
        -d '{"agent":"planner","task":"plan my study schedule"}'
    
    Body:
    {
      "agent": "planner|research|code|data|execution|orchestrator",
      "task": "Your task description"
    }
    
    Headers:
    - X-API-Key: Your API key (required)
    """
    try:
        # Get API key from header
        api_key = request.headers.get("X-API-Key", "").strip()
        if not api_key:
            raise HTTPException(status_code=401, detail="Missing X-API-Key header")
        
        # Validate API key
        if not validate_api_key(api_key):
            raise HTTPException(status_code=403, detail="Invalid or expired API key")
        
        data = await request.json()
        agent_name = data.get("agent", "").lower().strip()
        task = data.get("task", "")
        context = data.get("context", {})
        
        if not agent_name:
            raise HTTPException(status_code=400, detail="Missing 'agent' parameter")
        if not task:
            raise HTTPException(status_code=400, detail="Missing 'task' parameter")
        
        # Agent URLs mapping
        agent_urls = {
            "planner": os.getenv("PLANNER_URL", "http://localhost:8001"),
            "research": os.getenv("RESEARCH_URL", "http://localhost:8002"),
            "code": os.getenv("CODE_URL", "http://localhost:8003"),
            "data": os.getenv("DATA_URL", "http://localhost:8004"),
            "execution": os.getenv("EXECUTION_URL", "http://localhost:8005"),
            "orchestrator": os.getenv("ORCHESTRATOR_URL", "http://localhost:8010"),
        }
        
        if agent_name not in agent_urls:
            available = ", ".join(agent_urls.keys())
            raise HTTPException(status_code=400, detail=f"Unknown agent '{agent_name}'. Available: {available}")
        
        # Call the agent
        import httpx
        async with httpx.AsyncClient(timeout=120.0) as client:
            url = f"{agent_urls[agent_name]}/run"
            payload = {"task": task, "context": context}
            
            logger.info(f"[API] Executing {agent_name} with key {api_key[:10]}...")
            
            response = await client.post(url, json=payload)
            result = response.json()
            
            return result
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"API execute error: {e}")
        raise HTTPException(status_code=500, detail=f"Execution failed: {str(e)}")


@app.post("/api/keys/generate")
async def api_generate_key(name: str = "Default", expires_days: int = 365):
    """
    Generate a new API key.
    
    Query parameters:
    - name: Human-readable name for the key
    - expires_days: Days until expiration (0 = never expire)
    
    Usage:
      /api/keys/generate?name=MyKey&expires_days=30
    """
    try:
        api_key = generate_api_key(name=name, expires_days=expires_days)
        return {
            "api_key": api_key,
            "name": name,
            "expires_days": expires_days,
            "message": f"API key generated. Use X-API-Key header: {api_key}",
            "example_curl": f'curl -X POST http://localhost:8010/api/execute -H "X-API-Key: {api_key}" -H "Content-Type: application/json" -d \'{{"agent":"planner","task":"your task"}}\'',
            "example_powershell": f'Invoke-WebRequest -Uri "http://localhost:8010/api/execute" -Method POST -Headers @{{"X-API-Key"="{api_key}"}} -Body \'{{\"agent\":\"planner\",\"task\":\"your task\"}}\' -ContentType "application/json" -UseBasicParsing'
        }
    except Exception as e:
        logger.error(f"Key generation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/keys/list")
async def api_list_keys():
    """
    List all generated API keys and their status.
    """
    try:
        return {
            "keys": list_api_keys(),
            "total": len(list_api_keys())
        }
    except Exception as e:
        logger.error(f"List keys error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/keys/revoke")
async def api_revoke_key(api_key: str):
    """
    Revoke (disable) an API key.
    
    Query parameters:
    - api_key: The API key to revoke
    """
    try:
        if revoke_api_key(api_key):
            return {"message": f"API key {api_key[:10]}... revoked successfully"}
        else:
            raise HTTPException(status_code=404, detail="API key not found")
    except Exception as e:
        logger.error(f"Revoke key error: {e}")
        raise HTTPException(status_code=500, detail=str(e))



if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="info")
