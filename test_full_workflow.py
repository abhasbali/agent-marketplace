#!/usr/bin/env python
"""
Test the complete auth workflow: register → login → get API key.
"""
import requests
import json
import time

BASE_URL = "http://localhost:8000"

def test_complete_workflow():
    """Test complete authentication and API key workflow."""
    
    # Step 1: Register a new user
    print("\n" + "=" * 70)
    print("COMPLETE AUTH WORKFLOW TEST")
    print("=" * 70)
    
    timestamp = int(time.time())
    username = f"user{timestamp}"
    email = f"user{timestamp}@example.com"
    password = "TestPassword123"
    
    print(f"\n1. REGISTER NEW USER")
    print(f"   Username: {username}")
    print(f"   Email: {email}")
    print(f"   Password: {password}")
    
    register_resp = requests.post(f"{BASE_URL}/auth/register", json={
        "username": username,
        "password": password,
        "email": email
    })
    
    print(f"   Status: {register_resp.status_code}")
    if register_resp.status_code == 200:
        user_data = register_resp.json()
        print(f"   ✓ Registration successful")
        print(f"   User ID: {user_data.get('user_id')}")
        print(f"   Role: {user_data.get('role')}")
    else:
        print(f"   ✗ Registration failed: {register_resp.json()}")
        return False
    
    # Step 2: Login with the new user
    print(f"\n2. LOGIN WITH NEW USER")
    login_resp = requests.post(f"{BASE_URL}/auth/login", json={
        "username": username,
        "password": password
    })
    
    print(f"   Status: {login_resp.status_code}")
    if login_resp.status_code == 200:
        token_data = login_resp.json()
        access_token = token_data.get('access_token')
        print(f"   ✓ Login successful")
        print(f"   Token: {access_token[:40]}...")
        print(f"   Expires in: {token_data.get('expires_in')} seconds")
    else:
        print(f"   ✗ Login failed: {login_resp.json()}")
        return False
    
    # Step 3: Buy an API key for an agent
    print(f"\n3. PURCHASE API KEY FOR AGENT")
    headers = {"Authorization": f"Bearer {access_token}"}
    
    api_key_resp = requests.post(f"{BASE_URL}/agents/buy", json={
        "agent_name": "research"
    }, headers=headers)
    
    print(f"   Status: {api_key_resp.status_code}")
    if api_key_resp.status_code == 200:
        key_data = api_key_resp.json()
        api_key = key_data.get('api_key')  # Fixed: was 'key'
        print(f"   ✓ API key purchased")
        print(f"   Key: {api_key}")
        print(f"   Agent: {key_data.get('agent_name')}")
        print(f"   Expires: {key_data.get('expires_at')}")
    else:
        print(f"   ✗ API key purchase failed: {api_key_resp.json()}")
        return False
    
    # Step 4: Get list of user's API keys
    print(f"\n4. LIST USER'S API KEYS")
    keys_resp = requests.get(f"{BASE_URL}/agents/my-keys", headers=headers)
    
    print(f"   Status: {keys_resp.status_code}")
    if keys_resp.status_code == 200:
        keys_data = keys_resp.json()
        print(f"   ✓ API keys retrieved")
        print(f"   Total keys: {len(keys_data.get('api_keys', []))}")
        for key_info in keys_data.get('api_keys', []):
            print(f"     - {key_info.get('key_id', 'unknown')} ({key_info.get('agent_name')})")
    else:
        print(f"   ✗ Failed to retrieve API keys")
        print(f"   Response: {keys_resp.text[:200]}")
        return False
    
    print(f"\n" + "=" * 70)
    print("✓ COMPLETE WORKFLOW TEST PASSED")
    print("=" * 70)
    return True

if __name__ == "__main__":
    success = test_complete_workflow()
    exit(0 if success else 1)
