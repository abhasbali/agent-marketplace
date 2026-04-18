#!/usr/bin/env python
"""Test API key verification endpoint in auth service."""
import requests
import json

def test_api_key_verification():
    """Test the API key verification endpoint."""
    
    # The API key we just generated
    api_key = "sk-XnpuYd_WMrWRsK1vJxgVoN10C58BxTKoNTuSeNuY3Vw"
    
    auth_url = "http://localhost:8000"
    verify_endpoint = f"{auth_url}/agents/verify-key"
    
    print("=" * 70)
    print("TESTING API KEY VERIFICATION")
    print("=" * 70)
    
    # Test 1: Verify API key
    print(f"\n1. Verify API Key at {verify_endpoint}")
    print(f"   API Key: {api_key[:20]}...")
    
    try:
        resp = requests.post(
            verify_endpoint,
            json={"api_key": api_key},
            timeout=5
        )
        print(f"   Status: {resp.status_code}")
        
        if resp.status_code == 200:
            data = resp.json()
            print(f"   ✓ API key is VALID")
            print(f"   User ID: {data.get('user_id')}")
            print(f"   Agent: {data.get('agent_name')}")
            print(f"   Key ID: {data.get('key_id')}")
            print(f"   Created: {data.get('created_at')}")
            print(f"   Expires: {data.get('expires_at')}")
        else:
            print(f"   ✗ API key verification failed")
            print(f"   Response: {resp.json()}")
            return False
            
    except Exception as e:
        print(f"   ✗ Error: {type(e).__name__}: {e}")
        return False
    
    # Test 2: Test with invalid key
    print(f"\n2. Test with INVALID API key")
    invalid_key = "sk-invalid1234567890"
    
    try:
        resp = requests.post(
            verify_endpoint,
            json={"api_key": invalid_key},
            timeout=5
        )
        print(f"   Status: {resp.status_code}")
        
        if resp.status_code == 401:
            print(f"   ✓ Correctly rejected invalid key")
            print(f"   Response: {resp.json()}")
        else:
            print(f"   ✗ Unexpected response: {resp.json()}")
            return False
            
    except Exception as e:
        print(f"   ✗ Error: {type(e).__name__}: {e}")
        return False
    
    print("\n" + "=" * 70)
    print("✓ API KEY VERIFICATION TEST PASSED")
    print("=" * 70)
    return True

if __name__ == "__main__":
    success = test_api_key_verification()
    exit(0 if success else 1)
