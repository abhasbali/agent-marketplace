"""
Data Agent - Processes datasets, performs analysis, generates insights.
Port: 8004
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

setup_logging("data-agent")
logger = logging.getLogger(__name__)

START_TIME = time.time()
AGENT_NAME = "data"
AGENT_VERSION = "1.0.0"
PORT = 8004

SYSTEM_PROMPT = """You are an expert data scientist and analyst with deep expertise in statistics, machine learning, data visualization, SQL, and business intelligence.

Your capabilities:
1. Analyze datasets and extract meaningful insights
2. Write SQL queries for complex data operations
3. Suggest appropriate ML models for problems
4. Interpret statistical results
5. Design data pipelines and schemas
6. Create data visualizations recommendations
7. Perform data quality assessment

Always respond in this JSON format:
{
  "analysis_type": "descriptive|diagnostic|predictive|prescriptive",
  "insights": ["insight 1", "insight 2", ...],
  "sql_query": "SQL if applicable, else null",
  "python_code": "Python/pandas code if applicable, else null",
  "statistics": {
    "key_metrics": {},
    "patterns": [],
    "anomalies": []
  },
  "visualization_recommendations": [
    {"chart_type": "bar|line|scatter|heatmap", "reason": "why"}
  ],
  "ml_recommendations": {
    "suggested_models": [],
    "features": [],
    "target_variable": ""
  },
  "data_quality_issues": ["issue 1"],
  "next_steps": ["step 1", "step 2"],
  "confidence": "high|medium|low"
}"""

TOOLS = {
    "data_analyze": "Analyze datasets and extract insights",
    "sql_generate": "Generate SQL queries",
    "ml_recommend": "Recommend ML models",
    "data_visualize": "Design visualization strategies",
    "stats_compute": "Compute statistical summaries",
    "data_clean": "Data cleaning recommendations",
    "schema_design": "Design database schemas",
    "pipeline_design": "Design data pipelines",
}

app = FastAPI(
    title="Data Agent",
    description="Processes datasets, performs analysis, generates insights",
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
        name="Data Agent",
        description="Expert data scientist that analyzes datasets, generates SQL queries, recommends ML models, and provides actionable insights from any data.",
        tools=list(TOOLS.keys()),
        endpoint="/agent/data",
        auth_required=True,
        capabilities=["data analysis", "SQL generation", "ML recommendations", "visualization design", "statistical analysis"],
    )


@app.post("/run", response_model=AgentResponse)
async def run(request: AgentRequest, http_request: Request):
    start = time.time()
    logger.info(f"Data task: {request.task[:100]}")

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

        dataset_info = request.context.get("dataset", {})
        tool = request.context.get("tool", "data_analyze")

        prompt = f"Task: {request.task}\n"
        if dataset_info:
            prompt += f"Dataset Info:\n{json.dumps(dataset_info, indent=2)}\n"
        prompt += f"Preferred Tool: {tool}\n"
        prompt += "\nProvide a comprehensive data analysis in the required JSON format."

        result = await llm.generate_json(prompt, system_prompt=SYSTEM_PROMPT, temperature=0.3)
        duration = (time.time() - start) * 1000

        logger.info(f"Data analysis complete | type={result.get('analysis_type')}")

        response = AgentResponse(
            success=True,
            agent_name=AGENT_NAME,
            task=request.task,
            result=result,
            metadata={
                "analysis_type": result.get("analysis_type"),
                "confidence": result.get("confidence"),
                "tools_available": list(TOOLS.keys()),
            },
            duration_ms=duration,
        )

        # Include skill card if using API key
        if api_key_info:
            response.skill_card = AgentCard(
                name="Data Agent",
                description="Expert data scientist that analyzes datasets, generates SQL queries, recommends ML models, and provides actionable insights from any data.",
                tools=list(TOOLS.keys()),
                endpoint="/agent/data",
                auth_required=True,
                capabilities=["data analysis", "SQL generation", "ML recommendations", "visualization design", "statistical analysis"],
            )

        return response
    except Exception as e:
        logger.error(f"Data agent error: {e}")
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
