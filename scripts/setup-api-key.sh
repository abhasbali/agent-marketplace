#!/bin/bash
# Quick API Key Setup Script
# This script helps you quickly get an API key and test an agent

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
AUTH_URL="http://localhost:8000"
DEFAULT_USERNAME="admin"
DEFAULT_PASSWORD="Admin@1234!"

echo -e "${GREEN}=== AgentOS API Key Setup ===${NC}"
echo ""

# Step 1: Login
echo -e "${YELLOW}Step 1: Logging in...${NC}"
echo "Username: $DEFAULT_USERNAME"
echo "Password: (hidden)"
echo ""

LOGIN_RESPONSE=$(curl -s -X POST "$AUTH_URL/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"$DEFAULT_USERNAME\",\"password\":\"$DEFAULT_PASSWORD\"}")

BEARER_TOKEN=$(echo "$LOGIN_RESPONSE" | grep -o '"access_token":"[^"]*' | cut -d'"' -f4)

if [ -z "$BEARER_TOKEN" ]; then
    echo -e "${YELLOW}Failed to login. Response: $LOGIN_RESPONSE${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Logged in successfully${NC}"
echo "Bearer Token: ${BEARER_TOKEN:0:20}..."
echo ""

# Step 2: List agents
echo -e "${YELLOW}Step 2: Available agents:${NC}"
curl -s "$AUTH_URL/agents/marketplace" | grep -o '"name":"[^"]*' | cut -d'"' -f4 | nl
echo ""

# Step 3: Choose agent
echo -e "${YELLOW}Step 3: Choose an agent to buy access for:${NC}"
read -p "Enter agent name (code/research/data/planner/execution/orchestrator): " AGENT_NAME

# Step 4: Buy agent
echo -e "${YELLOW}Step 4: Buying access to $AGENT_NAME agent...${NC}"
BUY_RESPONSE=$(curl -s -X POST "$AUTH_URL/agents/buy" \
  -H "Authorization: Bearer $BEARER_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"agent_name\":\"$AGENT_NAME\",\"expires_in_days\":90}")

API_KEY=$(echo "$BUY_RESPONSE" | grep -o '"api_key":"[^"]*' | cut -d'"' -f4)
KEY_ID=$(echo "$BUY_RESPONSE" | grep -o '"key_id":"[^"]*' | cut -d'"' -f4)

if [ -z "$API_KEY" ]; then
    echo -e "${YELLOW}Failed to buy agent. Response: $BUY_RESPONSE${NC}"
    exit 1
fi

echo -e "${GREEN}✓ API key generated!${NC}"
echo -e "${YELLOW}SAVE THIS KEY - You won't see it again!${NC}"
echo -e "${GREEN}Key ID: $KEY_ID${NC}"
echo -e "${GREEN}API Key: $API_KEY${NC}"
echo ""

# Step 5: Set environment variables
echo -e "${YELLOW}Step 5: Setting up environment variables...${NC}"
export AGENT_API_KEY="$API_KEY"

# Get agent port
case $AGENT_NAME in
    planner) PORT=8001 ;;
    research) PORT=8002 ;;
    code) PORT=8003 ;;
    data) PORT=8004 ;;
    execution) PORT=8005 ;;
    orchestrator) PORT=8010 ;;
    *) echo "Unknown agent"; exit 1 ;;
esac

export AGENT_URL="http://localhost:$PORT"

echo -e "${GREEN}✓ Environment variables set:${NC}"
echo "export AGENT_API_KEY='$API_KEY'"
echo "export AGENT_URL='$AGENT_URL'"
echo ""

# Step 6: Test the agent
echo -e "${YELLOW}Step 6: Testing the agent...${NC}"
echo "Making a test request to $AGENT_NAME agent..."
echo ""

# Different test prompts for different agents
case $AGENT_NAME in
    planner)
        TEST_TASK="Plan a project to build a web application"
        ;;
    research)
        TEST_TASK="Research the history of programming languages"
        ;;
    code)
        TEST_TASK="Write a function to calculate factorial"
        ;;
    data)
        TEST_TASK="Explain how to analyze sales data"
        ;;
    execution)
        TEST_TASK="Describe steps to create a file with content"
        ;;
    orchestrator)
        TEST_TASK="Build a Python web scraper for news articles"
        ;;
esac

TEST_RESPONSE=$(curl -s -X POST "$AGENT_URL/run" \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"task\":\"$TEST_TASK\",\"context\":{}}")

# Check if response is successful
if echo "$TEST_RESPONSE" | grep -q '"success":true'; then
    echo -e "${GREEN}✓ Test successful!${NC}"
    echo ""
    echo "Response snippet:"
    echo "$TEST_RESPONSE" | jq '.result | keys' 2>/dev/null || echo "$TEST_RESPONSE" | head -c 200
    echo ""
    echo -e "${GREEN}Skill Card Information:${NC}"
    echo "$TEST_RESPONSE" | jq '.skill_card' 2>/dev/null || echo "(No skill card in response)"
    echo ""
else
    echo -e "${YELLOW}Test failed or returned un expected response${NC}"
    echo "$TEST_RESPONSE" | jq '.' 2>/dev/null || echo "$TEST_RESPONSE"
    exit 1
fi

# Step 7: Show usage examples
echo -e "${GREEN}=== Setup Complete! ===${NC}"
echo ""
echo -e "${GREEN}Quick Usage Examples:${NC}"
echo ""
echo "1. Using environment variables:"
echo '   curl -X POST $AGENT_URL/run \'
echo '     -H "X-API-Key: $AGENT_API_KEY" \'
echo '     -H "Content-Type: application/json" \'
echo '     -d '\''{"task": "Your task here"}'\'''
echo ""
echo "2. Direct API key in command:"
echo '   curl -X POST http://localhost:'"$PORT"'/run \'
echo '     -H "X-API-Key: '"$API_KEY"'" \'
echo '     -H "Content-Type: application/json" \'
echo '     -d '\''{"task": "Your task here"}'\'''
echo ""
echo "3. List your API keys:"
echo "   curl http://localhost:8000/agents/my-keys \\"
echo "     -H \"Authorization: Bearer $BEARER_TOKEN\""
echo ""

# Save to .env file if user wants
read -p "Save API key to .env file? (y/n): " -n 1 -r
echo

if [[ $REPLY =~ ^[Yy]$ ]]; then
    {
        echo ""
        echo "# API Key for $AGENT_NAME agent (expires in 90 days)"
        echo "AGENT_API_KEY='$API_KEY'"
        echo "AGENT_NAME='$AGENT_NAME'"
        echo "AGENT_URL='$AGENT_URL'"
        echo "AGENT_PORT='$PORT'"
    } >> .env
    echo -e "${GREEN}✓ Saved to .env${NC}"
fi

echo ""
echo -e "${GREEN}All done! Your API key is ready to use.${NC}"
echo ""
