#!/usr/bin/env python3
"""
AgentOS Client - Simple Python wrapper for calling agents
Usage: python client_example.py --agent planner --task "your task here"
"""
import requests
import json
import argparse
import sys

# Configuration
AGENT_HOST = "192.168.1.2"  # Change this to the server's IP or "localhost"
AGENTS = {
    "planner": 8001,
    "research": 8002,
    "code": 8003,
    "data": 8004,
    "execution": 8005,
    "orchestrator": 8010,
}

def call_agent(agent_name, task, context=None):
    """Call an agent endpoint with the given task"""
    if agent_name not in AGENTS:
        print(f"Error: Unknown agent '{agent_name}'")
        print(f"Available agents: {', '.join(AGENTS.keys())}")
        return None
    
    port = AGENTS[agent_name]
    url = f"http://{AGENT_HOST}:{port}/run"
    
    headers = {"Content-Type": "application/json"}
    payload = {
        "task": task,
        "context": context or {}
    }
    
    print(f"[*] Calling {agent_name} agent at {url}")
    print(f"[*] Task: {task}\n")
    
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=120)
        response.raise_for_status()
        
        result = response.json()
        
        # Pretty print the result
        print(f"[✓] Response from {agent_name}:")
        print("-" * 60)
        print(json.dumps(result, indent=2))
        print("-" * 60)
        
        return result
        
    except requests.exceptions.ConnectionError:
        print(f"[✗] Error: Could not connect to {agent_name} at {url}")
        print(f"    Make sure the server is running and accessible at {AGENT_HOST}")
        return None
    except requests.exceptions.Timeout:
        print(f"[✗] Error: Request timeout (took longer than 120 seconds)")
        return None
    except requests.exceptions.HTTPError as e:
        print(f"[✗] HTTP Error: {e.response.status_code}")
        print(f"    Response: {e.response.text}")
        return None
    except Exception as e:
        print(f"[✗] Error: {str(e)}")
        return None

def main():
    parser = argparse.ArgumentParser(
        description="AgentOS CLI - Call any agent with a simple command",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python client_example.py --agent planner --task "plan my study schedule"
  python client_example.py --agent research --task "what is machine learning"
  python client_example.py --agent code --task "write a python hello world program"
  python client_example.py --agent data --task "analyze this dataset"
        """
    )
    
    parser.add_argument(
        "--agent", "-a",
        required=True,
        help="Agent to call: planner, research, code, data, execution, orchestrator"
    )
    parser.add_argument(
        "--task", "-t",
        required=True,
        help="Task description for the agent"
    )
    parser.add_argument(
        "--context", "-c",
        default="{}",
        help="Additional context as JSON (optional)"
    )
    parser.add_argument(
        "--host",
        default="192.168.1.2",
        help="Server host (default: 192.168.1.2)"
    )
    
    args = parser.parse_args()
    
    # Update host if provided
    global AGENT_HOST
    AGENT_HOST = args.host
    
    # Parse context
    try:
        context = json.loads(args.context)
    except json.JSONDecodeError:
        print(f"[✗] Error: Invalid JSON in context: {args.context}")
        sys.exit(1)
    
    # Call the agent
    result = call_agent(args.agent, args.task, context)
    
    sys.exit(0 if result else 1)

if __name__ == "__main__":
    main()
