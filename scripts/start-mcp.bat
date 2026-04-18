@echo off
REM Start all agent MCP servers for Claude/AI integration
REM These allow Claude, ChatGPT, and other AI systems to use your agents

echo Starting AgentOS MCP Servers...
echo.

REM Check if venv exists and activate
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

REM Start unified MCP server
echo Starting Unified MCP Server...
echo This server exposes all agents as tools to Claude and other AI systems
echo.

python mcp_server.py

pause
