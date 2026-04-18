# MCP (Model Context Protocol) Setup Guide

All agents in AgentOS now have **Skill Cards** and **MCP (Model Context Protocol)** support. This allows your agents to be used natively within Claude, ChatGPT, and other AI systems.

## What is MCP?

**Model Context Protocol (MCP)** is an open standard by Anthropic that allows AI systems to:
- Use your agents as native tools
- Call them directly from conversations
- Stream responses
- Access real-time data from your platform

## Architecture

```
┌─────────────────────────────────────────┐
│  External AI (Claude, ChatGPT, Local)  │
└────────────┬────────────────────────────┘
             │
    ┌────────▼─────────────┐
    │   AgentOS MCP Server │
    │  (mcp_server.py)     │
    └────────┬─────────────┘
             │
    ┌────────▼──────────────────────────────┐
    │  Agent Services                       │
    │  ├─ Planner (8001)     [Skill Card]   │
    │  ├─ Research (8002)    [Skill Card]   │
    │  ├─ Code (8003)        [Skill Card]   │
    │  ├─ Data (8004)        [Skill Card]   │
    │  └─ Execution (8005)   [Skill Card]   │
    └───────────────────────────────────────┘
```

## Skill Cards

Each agent has a **Skill Card** endpoint that provides metadata:

```bash
# Get agent metadata
curl http://localhost:8001/card  # Planner
curl http://localhost:8002/card  # Research
curl http://localhost:8003/card  # Code
curl http://localhost:8004/card  # Data
curl http://localhost:8005/card  # Execution
```

Response format:
```json
{
  "name": "Planner Agent",
  "description": "Decomposes complex tasks into structured subtasks...",
  "tools": ["task_decomposition", "agent_routing", "dependency_mapping"],
  "endpoint": "/agent/planner",
  "capabilities": ["task planning", "workflow design", "agent orchestration"],
  "version": "1.0.0",
  "status": "active",
  "auth_required": true
}
```

## MCP Server Setup

### 1. **Install MCP (Already Done)**
```bash
pip install mcp>=0.1.0
```

Check [requirements.txt](../requirements.txt) - MCP is already added.

### 2. **Start the Agents**
```bash
# Start all agents
bash scripts/start-local.sh

# Or on Windows:
.\scripts\start-local.bat
```

### 3. **Start the MCP Server**

**Option A: Unified MCP Server (Recommended)**
```bash
# Start the unified MCP server that exposes all agents as tools
bash scripts/start-mcp.sh

# Or on Windows:
.\scripts\start-mcp.bat

# Or directly:
python mcp_server.py
```

This starts a server that exposes 6 tools:
- `orchestrator` - Master orchestrator (best for complex tasks)
- `planner` - Task decomposition
- `research` - Information retrieval
- `code` - Code generation/debugging
- `data` - Data analysis
- `execution` - Tool execution

**Option B: Individual MCP Servers**
```bash
# Start individual agent MCP servers
cd agents/planner && python mcp_server.py
cd agents/research && python mcp_server.py
cd agents/code && python mcp_server.py
cd agents/data && python mcp_server.py
cd agents/execution && python mcp_server.py
```

Each agent directory has its own `mcp_server.py` that exposes that agent as a tool.

## Integration with Claude

### Using with Claude Desktop

1. **Edit Claude Desktop config:**
   - **macOS**: `~/Library/Application\ Support/Claude/claude_desktop_config.json`
   - **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

2. **Add AgentOS MCP server:**
```json
{
  "mcpServers": {
    "agentOS": {
      "command": "python",
      "args": ["/path/to/multi-agent-platform/mcp_server.py"],
      "env": {
        "PATH": "/path/to/multi-agent-platform/venv/bin:$PATH"
      }
    }
  }
}
```

3. **Restart Claude Desktop** - agents will appear as tools

### Using with Claude API

```python
import anthropic
import subprocess
import json

# Start MCP server
mcp_process = subprocess.Popen(
    ["python", "mcp_server.py"],
    cwd="/path/to/multi-agent-platform"
)

# Use Claude with MCP
client = anthropic.Anthropic()
response = client.messages.create(
    model="claude-3-5-sonnet-20241022",
    max_tokens=4096,
    tools=[
        {
            "type": "function",
            "function": {
                "name": "research",
                "description": "Research any topic...",
                # ... tool schema from mcp_server.py
            }
        }
    ],
    messages=[
        {
            "role": "user",
            "content": "Research the latest AI trends and summarize them"
        }
    ]
)
```

## Tool Definitions & Parameters

### Orchestrator Tool
```python
{
    "name": "orchestrator",
    "description": "Master orchestrator that coordinates all agents",
    "parameters": {
        "query": "str (required) - Your question or task",
        "parallel": "bool (optional) - Run tasks in parallel for speed"
    }
}
```

### Planner Tool
```python
{
    "name": "planner",
    "description": "Decompose complex tasks into subtasks",
    "parameters": {
        "task": "str (required) - Task to decompose"
    }
}
```

### Research Tool
```python
{
    "name": "research",
    "description": "Research and synthesize information",
    "parameters": {
        "query": "str (required) - Research topic",
        "tool": "str (optional) - web_search, summarize, fact_check, compare, timeline, extract_entities"
    }
}
```

### Code Tool
```python
{
    "name": "code",
    "description": "Generate, debug, refactor code",
    "parameters": {
        "task": "str (required) - Code task",
        "language": "str (optional) - python, javascript, java, cpp, go, etc.",
        "action": "str (optional) - generate, debug, explain, refactor, review, test",
        "existing_code": "str (optional) - Code to debug/refactor"
    }
}
```

### Data Tool
```python
{
    "name": "data",
    "description": "Analyze data, generate SQL, ML recommendations",
    "parameters": {
        "task": "str (required) - Analysis task",
        "tool": "str (optional) - data_analyze, sql_generate, ml_recommend, data_visualize, etc.",
        "dataset": "dict (optional) - Dataset metadata"
    }
}
```

### Execution Tool
```python
{
    "name": "execution",
    "description": "Execute tools and manage workflows",
    "parameters": {
        "task": "str (required) - Task description",
        "tool": "str (optional) - shell_execute, file_read, file_write, http_request, etc.",
        "command": "str (optional) - Command to execute"
    }
}
```

## Usage Examples

### Example 1: Ask Claude to Research Something
```
"Use the research tool to find the latest breakthroughs in protein folding"
```
Claude will automatically call the research agent and stream results.

### Example 2: Ask Claude to Generate Code
```
"Generate a Python function to fetch and parse JSON data from an API"
```
Claude will use the code agent.

### Example 3: Complex Multi-Agent Task
```
"Research the top 3 Python frameworks, then generate boilerplate code for each, and create a comparison"
```
Claude will orchestrate multiple agents automatically.

## Verification

### Check Skill Cards
```bash
# All agents expose their capabilities via /card endpoint
curl http://localhost:8001/card | jq .
curl http://localhost:8002/card | jq .
curl http://localhost:8003/card | jq .
curl http://localhost:8004/card | jq .
curl http://localhost:8005/card | jq .
```

### Health Check
```bash
curl http://localhost:8001/health
curl http://localhost:8002/health
curl http://localhost:8003/health
curl http://localhost:8004/health
curl http://localhost:8005/health
curl http://localhost:8010/health  # Orchestrator
```

### Test MCP Server
```bash
# Start MCP server
python mcp_server.py

# In another terminal, test with curl (or use Claude)
curl -X POST http://localhost:8020/tools -d '{"query": "What is machine learning?"}'
```

## Troubleshooting

### MCP Server Won't Start
```bash
# Check if agents are running
curl http://localhost:8001/health

# Install MCP if missing
pip install mcp>=0.1.0

# Check Python version (3.8+)
python --version
```

### Claude Can't Find Tools
1. Make sure MCP server is running
2. Restart Claude Desktop
3. Check config file path is correct
4. Verify agents are accessible on ports 8001-8005

### Tools Not Responding
1. Check agent logs: `curl http://localhost:XXXX/health`
2. Verify internet if using external APIs
3. Check agent error logs in `start-local.sh` output

## File Structure

```
multi-agent-platform/
├── mcp_server.py                    # Unified MCP server (all agents)
├── common/
│   └── mcp.py                       # MCP helper utilities
├── agents/
│   ├── planner/
│   │   ├── main.py                  # Agent with /card endpoint
│   │   └── mcp_server.py            # Individual MCP server
│   ├── research/
│   │   ├── main.py                  # Agent with /card endpoint
│   │   └── mcp_server.py            # Individual MCP server
│   ├── code/
│   │   ├── main.py                  # Agent with /card endpoint
│   │   └── mcp_server.py            # Individual MCP server
│   ├── data/
│   │   ├── main.py                  # Agent with /card endpoint
│   │   └── mcp_server.py            # Individual MCP server
│   └── execution/
│       ├── main.py                  # Agent with /card endpoint
│       └── mcp_server.py            # Individual MCP server
├── scripts/
│   ├── start-mcp.sh                 # Start MCP (Linux/Mac)
│   └── start-mcp.bat                # Start MCP (Windows)
└── requirements.txt                 # Updated with mcp>=0.1.0
```

## What's Next?

1. ✅ All agents have skill cards (`/card` endpoints)
2. ✅ All agents have MCP server support
3. ✅ Unified MCP server exposes all agents as tools
4. 🎯 Connect to Claude Desktop and start using agents in conversations
5. 🎯 Build custom GPTs powered by AgentOS
6. 🎯 Integrate into your AI workflows

## Learn More

- [MCP Specification](https://spec.modelcontextprotocol.io/)
- [Claude Documentation](https://claude.ai/docs)
- [Anthropic Blog - MCP](https://www.anthropic.com/news/model-context-protocol)

---

**Need help?** Check logs with:
```bash
# Agent logs
tail -f start-local.log

# MCP server logs (running in foreground)
python mcp_server.py
```
