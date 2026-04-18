# MCP (Model Context Protocol) Integration Guide

## What is MCP?

**Model Context Protocol (MCP)** is an open standard developed by Anthropic that allows AI systems to safely integrate external tools and data sources. It enables:

- ✓ Claude, ChatGPT, and other AI assistants to use your agents as "tools"
- ✓ Standardized communication between AI and external systems
- ✓ Safe execution of agent capabilities within AI conversations
- ✓ Rich context sharing and real-time data access

---

## Why Add MCP to AgentOS?

### Current State
Your agents are powerful but siloed:
- Only accessible via HTTP APIs
- Require manual integration
- Limited to direct API calls

### With MCP
Your agents become "super-powered":
- ✓ Available inside Claude conversations
- ✓ Automatically available in ChatGPT custom GPTs
- ✓ Discoverable by AI systems
- ✓ Rich tool descriptions and parameters
- ✓ Streaming responses supported
- ✓ Safe execution context

### Use Cases
1. **Claude Integration**: "I have access to a multi-agent research system. Help me research X."
2. **ChatGPT Custom GPT**: Build a specialized GPT powered by your agents
3. **Local Models**: Use with Ollama, LLaMA, Mistral
4. **Autonomous Agents**: Let other AI systems orchestrate your agents

---

## Installation

### Step 1: Install MCP Package
```bash
# Activate your venv first
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install MCP SDK
pip install mcp
```

Update `requirements.txt`:
```
mcp>=0.1.0
```

### Step 2: Verify Installation
```bash
python -c "import mcp; print(mcp.__version__)"
```

---

## Architecture: MCP Integration for AgentOS

```
┌─────────────────────────────────────────────────────────────┐
│ External AI System (Claude, ChatGPT, Local Model)           │
└────────────────────┬────────────────────────────────────────┘
                     │ MCP Protocol (JSON-RPC)
                     │
┌────────────────────┴────────────────────────────────────────┐
│ MCP Server (Your AgentOS Wrapper)                           │
│ - Exposes agents as MCP Tools                               │
│ - Handles tool calls from AI                                │
│ - Returns results back to AI                                │
└────────────────────┬────────────────────────────────────────┘
                     │ HTTP API
                     │
┌────────────────────┴────────────────────────────────────────┐
│ AgentOS Orchestrator & Agents                               │
│ - Runs agent orchestration                                  │
│ - Executes specialized agents                               │
│ - Returns results to MCP server                             │
└─────────────────────────────────────────────────────────────┘
```

---

## Basic Implementation

### Option 1: Simple HTTP Wrapper (Quickest)

Create `mcp_server.py`:

```python
"""
MCP Server for AgentOS
Exposes AgentOS agents as MCP tools for Claude, ChatGPT, etc.
"""

from mcp.server import Server
from mcp.types import Tool, TextContent, ToolResult
import httpx
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize MCP Server
server = Server("agentOS")

# Define available tools
ORCHESTRATOR_URL = "http://localhost:8010"
ORCHESTRATOR_TOOL = {
    "name": "orchestrator",
    "description": "Multi-agent orchestrator that decomposes complex tasks and uses specialized agents (planner, research, code, data, execution) to provide comprehensive answers",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The user's question or task that needs to be solved"
            },
            "parallel": {
                "type": "boolean",
                "description": "Execute agent tasks in parallel for faster processing (default: false)",
                "default": False
            }
        },
        "required": ["query"]
    }
}

@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools."""
    return [ORCHESTRATOR_TOOL]

@server.call_tool()
async def call_tool(name: str, arguments: dict) -> ToolResult:
    """Execute a tool call from the AI system."""
    logger.info(f"Tool call: {name} with args: {arguments}")
    
    if name == "orchestrator":
        return await handle_orchestrator_call(arguments)
    else:
        return {
            "type": "text",
            "text": f"Unknown tool: {name}"
        }

async def handle_orchestrator_call(arguments: dict) -> ToolResult:
    """Handle orchestrator tool calls."""
    query = arguments.get("query", "")
    parallel = arguments.get("parallel", False)
    
    if not query:
        return {
            "type": "text",
            "text": "Error: 'query' parameter is required"
        }
    
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{ORCHESTRATOR_URL}/agents/public/orchestrator",
                json={
                    "query": query,
                    "parallel": parallel,
                    "context": {}
                },
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                result = response.json()
                
                # Format response for AI system
                output = f"""
**Final Answer:**
{result.get('final_answer', 'No response')}

**Agents Used:** {', '.join(result.get('agents_used', []))}
**Processing Time:** {result.get('total_duration_ms', 0):.0f}ms
**Session ID:** {result.get('session_id', 'N/A')}
"""
                
                return {
                    "type": "text",
                    "text": output
                }
            else:
                return {
                    "type": "text",
                    "text": f"Error: Orchestrator returned {response.status_code}"
                }
    
    except Exception as e:
        logger.error(f"Error calling orchestrator: {e}")
        return {
            "type": "text",
            "text": f"Error communicating with orchestrator: {str(e)}"
        }

if __name__ == "__main__":
    # Run MCP server
    # For stdio transport (recommended for Claude integration)
    import asyncio
    asyncio.run(server.run())
```

### Step 1: Create MCP Server File
```bash
# Create in project root
touch mcp_server.py
```

Then paste the code above.

### Step 2: Test MCP Server (Standalone)

```bash
# Start MCP server (runs on stdio)
python mcp_server.py
```

---

## Integration with Claude

### Prerequisites
- Claude API access (https://console.anthropic.com/)
- API key set in environment

### Connect to Claude
```python
"""
Example: Using AgentOS agents in Claude conversations
"""

from anthropic import Anthropic
import subprocess
import json

# Initialize Anthropic client
client = Anthropic()

# Start MCP server as subprocess
mcp_process = subprocess.Popen(
    ["python", "mcp_server.py"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
    bufsize=1
)

def call_mcp_tool(tool_name: str, tool_input: dict) -> str:
    """Call MCP tool and return result."""
    # Send tool call to MCP server via stdio
    request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": tool_name,
            "arguments": tool_input
        }
    }
    
    mcp_process.stdin.write(json.dumps(request) + "\n")
    mcp_process.stdin.flush()
    
    response_line = mcp_process.stdout.readline()
    response = json.loads(response_line)
    
    return response["result"]["text"]

def chat_with_agents(user_message: str) -> str:
    """Chat with Claude while giving it access to AgentOS agents."""
    
    messages = [
        {"role": "user", "content": user_message}
    ]
    
    # System prompt explaining available tools
    system = """You have access to a powerful multi-agent system called AgentOS. 
    It has specialized agents for:
    - Planning and task decomposition
    - Research and information gathering
    - Code generation and analysis
    - Data processing and analysis
    - Code execution (sandboxed)
    
    Use the orchestrator tool to leverage these agents for complex tasks.
    Break down complex questions into steps and use the tool when needed."""
    
    # Initial API call
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=2048,
        system=system,
        tools=[
            {
                "name": "orchestrator",
                "description": "Multi-agent orchestrator for complex tasks",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Your question or task"
                        },
                        "parallel": {
                            "type": "boolean",
                            "description": "Process in parallel (faster)"
                        }
                    },
                    "required": ["query"]
                }
            }
        ],
        messages=messages
    )
    
    # Process tool calls in a loop
    while response.stop_reason == "tool_use":
        # Find the tool use block
        tool_use = None
        for block in response.content:
            if block.type == "tool_use":
                tool_use = block
                break
        
        if not tool_use:
            break
        
        # Call the tool via MCP
        tool_result = call_mcp_tool(tool_use.name, tool_use.input)
        
        # Continue conversation with tool result
        messages.append({"role": "assistant", "content": response.content})
        messages.append({
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": tool_use.id,
                    "content": tool_result
                }
            ]
        })
        
        # Next API call
        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=2048,
            system=system,
            tools=[
                {
                    "name": "orchestrator",
                    "description": "Multi-agent orchestrator for complex tasks",
                    "input_schema": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string"},
                            "parallel": {"type": "boolean"}
                        },
                        "required": ["query"]
                    }
                }
            ],
            messages=messages
        )
    
    # Extract final text response
    final_text = ""
    for block in response.content:
        if hasattr(block, "text"):
            final_text += block.text
    
    return final_text

# Example usage
if __name__ == "__main__":
    response = chat_with_agents(
        "Research emerging AI trends in 2024 and create a structured summary with key insights"
    )
    print(response)
```

---

## Integration with ChatGPT

### Create a Custom GPT
1. Go to https://chat.openai.com/gpts/mine
2. Create new GPT
3. In **"Configure"** tab:
   - **Name**: "AgentOS Research Assistant"
   - **Description**: "Access to multi-agent research and analysis capabilities"
   - **Instructions**: 
     ```
     You have access to an advanced multi-agent system for research, 
     analysis, and code generation. Use it for complex tasks that 
     require multiple perspectives or specialized expertise.
     
     Break down complex requests into clear subtasks.
     ```

4. In **"Actions"** (or "Optional features" → "Actions"):
   - **Authentication**: API key authentication
   - **Schema**: Use OpenAPI spec below

### OpenAPI Spec for ChatGPT
```yaml
openapi: 3.0.0
info:
  title: AgentOS Orchestrator API
  version: 1.0.0
  description: Multi-agent orchestration for complex tasks

servers:
  - url: https://your-domain.com  # Your production URL
    description: AgentOS Orchestrator

paths:
  /agents/public/orchestrator:
    post:
      summary: Execute orchestrator task
      description: Decompose and execute complex tasks using specialized agents
      operationId: executeOrchestrator
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                query:
                  type: string
                  description: The task or question
                parallel:
                  type: boolean
                  description: Execute in parallel
              required:
                - query
      responses:
        '200':
          description: Successful orchestration
          content:
            application/json:
              schema:
                type: object
                properties:
                  final_answer:
                    type: string
                  agents_used:
                    type: array
                    items:
                      type: string
                  total_duration_ms:
                    type: number
```

---

## Advanced: Multi-Agent Tool Exposure

### Expose Each Agent Separately

```python
"""
Advanced MCP Server - Expose each agent as separate tool
"""

@server.list_tools()
async def list_tools() -> list[Tool]:
    """List all available agents as tools."""
    return [
        {
            "name": "orchestrator",
            "description": "Master orchestrator for complex multi-step tasks",
            "input_schema": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"]
            }
        },
        {
            "name": "researcher",
            "description": "Specialized research and information gathering",
            "input_schema": {
                "type": "object",
                "properties": {"topic": {"type": "string"}},
                "required": ["topic"]
            }
        },
        {
            "name": "coder",
            "description": "Code generation and analysis",
            "input_schema": {
                "type": "object",
                "properties": {
                    "request": {"type": "string"},
                    "language": {"type": "string"}
                },
                "required": ["request"]
            }
        },
        {
            "name": "data_analyst",
            "description": "Data processing and analysis",
            "input_schema": {
                "type": "object",
                "properties": {
                    "data": {"type": "string"},
                    "analysis": {"type": "string"}
                },
                "required": ["data"]
            }
        }
    ]

@server.call_tool()
async def call_tool(name: str, arguments: dict) -> ToolResult:
    """Route tool calls to appropriate agent."""
    agent_routes = {
        "orchestrator": f"{ORCHESTRATOR_URL}/agents/public/orchestrator",
        "researcher": f"{ORCHESTRATOR_URL}/../agents.research.main/run",
        "coder": f"{ORCHESTRATOR_URL}/../agents.code.main/run",
        "data_analyst": f"{ORCHESTRATOR_URL}/../agents.data.main/run",
    }
    
    url = agent_routes.get(name)
    if not url:
        return {"type": "text", "text": f"Unknown agent: {name}"}
    
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(url, json=arguments)
            result = response.json()
            return {"type": "text", "text": json.dumps(result, indent=2)}
    except Exception as e:
        return {"type": "text", "text": f"Error: {str(e)}"}
```

---

## Testing MCP locally

### Method 1: Using Claude Desktop (Recommended)
Install Claude for Desktop (https://claude.ai/desktop), then configure:

Edit `~/AppData/Roaming/Claude/claude_desktop_config.json` (Windows):
```json
{
  "mcpServers": {
    "agentOS": {
      "command": "python",
      "args": ["mcp_server.py"],
      "env": {
        "LOG_LEVEL": "debug"
      }
    }
  }
}
```

Then restart Claude Desktop and the agents should be available.

### Method 2: Test HTTP Endpoint
```bash
# Health check
curl http://localhost:8010/agents/discover

# Test orchestrator
curl -X POST http://localhost:8010/agents/public/orchestrator \
  -H "Content-Type: application/json" \
  -d '{"query": "What is 2+2?"}'
```

---

## Troubleshooting MCP

### "Module mcp not found"
```bash
pip install mcp
pip list | grep mcp
```

### MCP Server won't start
```bash
python mcp_server.py  # Run directly to see errors
python -u mcp_server.py  # Unbuffered output
```

### Tool calls not working
- Check orchestrator is running on port 8010
- Verify network connectivity
- Check firewall rules
- Review logs: Set LOG_LEVEL=debug

### Slow responses
- Increase Claude API timeout
- Enable parallel execution in queries
- Check LLM provider performance

---

## Production Checklist

- [ ] Install `mcp` package in requirements.txt
- [ ] Create production `mcp_server.py`
- [ ] Configure MCP authentication
- [ ] Deploy MCP server (docker, systemd, etc.)
- [ ] Update Claude Desktop config
- [ ] Test with Claude/ChatGPT
- [ ] Monitor MCP server logs
- [ ] Set rate limiting for MCP calls
- [ ] Document available tools
- [ ] Add MCP URL to documentation

---

## Resources

- **MCP Specification**: https://modelcontextprotocol.io/
- **Claude API Docs**: https://docs.anthropic.com/
- **MCP Python SDK**: https://github.com/anthropics/python-sdk
- **ChatGPT GPT Builder**: https://chat.openai.com/gpts/mine

---

## Next Steps

1. **OptionA (Quick)**: Implement simple HTTP wrapper above
2. **Option B (Advanced)**: Expose individual agents as separate tools
3. **Test**: Start MCP server, verify with curl
4. **Integrate**: Connect to Claude or ChatGPT
5. **Deploy**: Move to production environment
