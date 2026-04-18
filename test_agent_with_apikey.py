#!/usr/bin/env python
"""Test agent endpoint with API key authentication."""
import requests
import json

def test_agent_with_apikey():
    """Test calling an agent with API key authentication."""
    
    # The API key we just generated in the workflow test
    api_key = "sk-XnpuYd_WMrWRsK1vJxgVoN10C58BxTKoNTuSeNuY3Vw"
    
    agent_port = 8002  # research agent
    base_url = f"http://localhost:{agent_port}"
    
    print("=" * 70)
    print("TESTING AGENT API KEY AUTHENTICATION")
    print("=" * 70)
    
    # Test 1: Health check (no auth needed)
    print("\n1. Health Check (no auth)")
    try:
        resp = requests.get(f"{base_url}/health", timeout=5)
        print(f"   Status: {resp.status_code}")
        if resp.status_code == 200:
            print(f"   ✓ Agent is running")
            print(f"   Response: {resp.json()}")
        else:
            print(f"   ✗ Unexpected status: {resp.text}")
    except requests.exceptions.ConnectionError:
        print(f"   ✗ Cannot connect to {base_url}")
        print(f"   Make sure agents are running: python scripts/start-local.ps1")
        return False
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False
    
    # Test 2: Run endpoint with API key
    print(f"\n2. Call /run endpoint with API key")
    headers = {
        "X-API-Key": api_key,
        "Content-Type": "application/json"
    }
    
    payload = {
        "task": "Plan a study program"
    }
    
    print(f"   URL: POST {base_url}/run")
    print(f"   Headers: {dict(headers)}")
    print(f"   Body: {json.dumps(payload)}")
    
    try:
        resp = requests.post(
            f"{base_url}/run",
            headers=headers,
            json=payload,
            timeout=60  # Increased timeout for LLM processing
        )
        print(f"   Status: {resp.status_code}")
        
        if resp.status_code == 200:
            print(f"   ✓ Request successful")
            try:
                data = resp.json()
                print(f"   Response: {json.dumps(data, indent=2)}")
            except:
                print(f"   Response: {resp.text[:200]}")
        else:
            print(f"   ✗ Error: {resp.status_code}")
            print(f"   Response: {resp.text}")
            
    except Exception as e:
        print(f"   ✗ Error: {type(e).__name__}: {e}")
        return False
    
    print("\n" + "=" * 70)
    return True

if __name__ == "__main__":
    success = test_agent_with_apikey()
    exit(0 if success else 1)
