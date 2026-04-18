#!/bin/bash
# Start all agent MCP servers for Claude integration
# These allow Claude, ChatGPT, and other AI systems to use your agents

set -e

echo "Starting AgentOS MCP Servers..."
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if agents are running first
echo "Checking if agents are running..."
agents_ready=true
for port in 8001 8002 8003 8004 8005 8010; do
    if ! curl -s "http://localhost:${port}/health" > /dev/null 2>&1; then
        echo -e "${YELLOW}Warning: Agent on port ${port} is not running${NC}"
        agents_ready=false
    fi
done

if [ "$agents_ready" = false ]; then
    echo -e "${YELLOW}Please start agents first with: bash scripts/start-local.sh${NC}"
    echo ""
fi

# Activate venv if it exists
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
elif [ -f "venv/Scripts/activate" ]; then
    source venv/Scripts/activate
fi

# Start unified MCP server
echo -e "${GREEN}Starting Unified MCP Server (port 8020)...${NC}"
echo "This server exposes all agents as tools to Claude and other AI systems"
echo ""

python mcp_server.py
