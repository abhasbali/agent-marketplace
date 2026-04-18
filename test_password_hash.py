#!/usr/bin/env python
"""Test password hashing directly to diagnose bcrypt issue."""
import sys
import os
import logging

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

from auth_service.jwt_handler import hash_password, verify_password

print("=" * 70)
print("TESTING PASSWORD HASHING")
print("=" * 70)

# Test 1: Short password
print("\nTest 1: Short password (8 chars)")
short_pwd = "password"
print(f"Password: {short_pwd} (length: {len(short_pwd)})")
try:
    hashed = hash_password(short_pwd)
    print(f"✓ Hashed: {hashed[:40]}...")
    
    verified = verify_password(short_pwd, hashed)
    print(f"✓ Verified: {verified}")
except Exception as e:
    print(f"✗ Error: {type(e).__name__}: {e}")

# Test 2: Medium password
print("\nTest 2: Medium password (50 chars)")
medium_pwd = "a" * 50 + "password"
print(f"Password length: {len(medium_pwd)}")
try:
    hashed = hash_password(medium_pwd)
    print(f"✓ Hashed: {hashed[:40]}...")
    
    verified = verify_password(medium_pwd, hashed)
    print(f"✓ Verified: {verified}")
except Exception as e:
    print(f"✗ Error: {type(e).__name__}: {e}")

# Test 3: Long password (100 chars)
print("\nTest 3: Long password (100 chars)")
long_pwd = "a" * 100
print(f"Password length: {len(long_pwd)}")
try:
    hashed = hash_password(long_pwd)
    print(f"✓ Hashed: {hashed[:40]}...")
    
    verified = verify_password(long_pwd, hashed)
    print(f"✓ Verified: {verified}")
except Exception as e:
    print(f"✗ Error: {type(e).__name__}: {e}")

# Test 4: Real password from signup
print("\nTest 4: Real signup password")
signup_pwd = "kingsindian123"
print(f"Password: {signup_pwd} (length: {len(signup_pwd)})")
try:
    hashed = hash_password(signup_pwd)
    print(f"✓ Hashed: {hashed[:40]}...")
    
    verified = verify_password(signup_pwd, hashed)
    print(f"✓ Verified: {verified}")
except Exception as e:
    print(f"✗ Error: {type(e).__name__}: {e}")

print("\n" + "=" * 70)
