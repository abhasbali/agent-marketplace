#!/usr/bin/env python
"""
Test script to verify auth service endpoints are working.
"""
import requests
import json

BASE_URL = "http://localhost:8000"

print("Testing Auth Service Endpoints...")
print("=" * 60)

# Test 1: Health check
print("\n1. Health Check")
try:
    resp = requests.get(f"{BASE_URL}/health")
    print(f"   Status: {resp.status_code}")
    print(f"   Response: {resp.json()}")
except Exception as e:
    print(f"   ✗ Error: {e}")

# Test 2: Login with demo credentials
print("\n2. Login (admin)")
try:
    resp = requests.post(f"{BASE_URL}/auth/login", json={
        "username": "admin",
        "password": "Admin@1234!"
    })
    print(f"   Status: {resp.status_code}")
    data = resp.json()
    if resp.status_code == 200:
        print(f"   ✓ Login successful")
        print(f"   Token: {data['access_token'][:20]}...")
    else:
        print(f"   ✗ Error: {data}")
except Exception as e:
    print(f"   ✗ Error: {e}")

# Test 3: Register new user
print("\n3. Register New User")
try:
    resp = requests.post(f"{BASE_URL}/auth/register", json={
        "username": "testuser123",
        "password": "TestPass123!",
        "email": "testuser@example.com"
    })
    print(f"   Status: {resp.status_code}")
    data = resp.json()
    if resp.status_code == 200:
        print(f"   ✓ Registration successful")
        print(f"   User: {data['username']}")
    else:
        print(f"   ✗ Error: {data}")
except Exception as e:
    print(f"   ✗ Error: {e}")

print("\n" + "=" * 60)
print("Testing complete!")
