#!/usr/bin/env python3
"""
Security audit script — checks common misconfigurations before deploy.
Run: python3 scripts/security_check.py
"""
import os
import sys
import re

RED   = '\033[0;31m'
GREEN = '\033[0;32m'
YELLOW= '\033[1;33m'
BLUE  = '\033[0;34m'
NC    = '\033[0m'

checks_passed = 0
checks_failed = 0
warnings = 0


def ok(msg):
    global checks_passed
    checks_passed += 1
    print(f"  {GREEN}✓{NC} {msg}")


def fail(msg):
    global checks_failed
    checks_failed += 1
    print(f"  {RED}✗{NC} {RED}{msg}{NC}")


def warn(msg):
    global warnings
    warnings += 1
    print(f"  {YELLOW}⚠{NC} {msg}")


def section(title):
    print(f"\n{BLUE}── {title} ──{NC}")


# Load env
env = {}
env_file = ".env"
if os.path.exists(env_file):
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()

print(f"\n{BLUE}=== AgentOS Security Audit ==={NC}")

# ── Auth & Secrets ────────────────────────────────────────────
section("Secrets & Auth")
jwt_secret = env.get("JWT_SECRET_KEY", "")
if not jwt_secret:
    fail("JWT_SECRET_KEY not set in .env")
elif jwt_secret == "your-super-secret-jwt-key-min-32-chars-change-this":
    fail("JWT_SECRET_KEY is still the default placeholder — CHANGE IT!")
elif len(jwt_secret) < 32:
    fail(f"JWT_SECRET_KEY too short ({len(jwt_secret)} chars) — use 32+ chars")
else:
    ok(f"JWT_SECRET_KEY is set and sufficient length ({len(jwt_secret)} chars)")

agent_secret = env.get("INTERNAL_AGENT_SECRET", "")
if not agent_secret or agent_secret == "your-internal-agent-secret-change-this":
    fail("INTERNAL_AGENT_SECRET is default or missing — CHANGE IT!")
else:
    ok("INTERNAL_AGENT_SECRET is customized")

admin_pass = env.get("ADMIN_PASSWORD", "Admin@1234!")
if admin_pass == "Admin@1234!":
    warn("ADMIN_PASSWORD is still default — change before production deploy")
else:
    ok("ADMIN_PASSWORD has been changed")

# ── Token Expiry ──────────────────────────────────────────────
section("Token Configuration")
access_exp = int(env.get("ACCESS_TOKEN_EXPIRE_MINUTES", 30))
if access_exp > 60:
    warn(f"ACCESS_TOKEN_EXPIRE_MINUTES={access_exp} is long — recommend ≤30 mins")
else:
    ok(f"Access token expiry: {access_exp} minutes")

refresh_exp = int(env.get("REFRESH_TOKEN_EXPIRE_DAYS", 7))
if refresh_exp > 30:
    warn(f"REFRESH_TOKEN_EXPIRE_DAYS={refresh_exp} is very long — recommend ≤7 days")
else:
    ok(f"Refresh token expiry: {refresh_exp} days")

# ── Rate Limiting ─────────────────────────────────────────────
section("Rate Limiting")
rate_req = int(env.get("RATE_LIMIT_REQUESTS", 60))
rate_win = int(env.get("RATE_LIMIT_WINDOW", 60))
if rate_req > 200:
    warn(f"RATE_LIMIT_REQUESTS={rate_req} is very high — consider reducing")
else:
    ok(f"Rate limit: {rate_req} requests per {rate_win}s")

# ── Execution Safety ──────────────────────────────────────────
section("Execution Agent Safety")
safe_exec = env.get("SAFE_EXECUTION", "true").lower()
if safe_exec == "true":
    ok("SAFE_EXECUTION=true — dangerous commands are blocked")
else:
    fail("SAFE_EXECUTION=false — all shell commands are allowed (DANGEROUS in prod!)")

# ── Environment ───────────────────────────────────────────────
section("Environment")
environment = env.get("ENVIRONMENT", "development")
if environment == "production":
    ok("ENVIRONMENT=production (HttpOnly cookie secure flag enabled)")
else:
    warn(f"ENVIRONMENT={environment} — set to 'production' for deployment")

# ── CORS ──────────────────────────────────────────────────────
section("CORS")
cors = env.get("CORS_ORIGINS", "http://localhost:3000")
if "*" in cors:
    fail("CORS_ORIGINS contains wildcard '*' — restrict to specific origins in production")
else:
    ok(f"CORS origins restricted to: {cors}")

# ── Source code scan ─────────────────────────────────────────
section("Source Code Scan")
DANGEROUS_PATTERNS = [
    (r'JWT_SECRET\s*=\s*["\'][^"\']{5,}["\']', "Hardcoded JWT secret"),
    (r'password\s*=\s*["\'][^"\']{4,}["\']', "Hardcoded password"),
    (r'secret\s*=\s*["\'][^"\']{8,}["\']', "Hardcoded secret"),
    (r'api_key\s*=\s*["\'][^"\']{8,}["\']', "Hardcoded API key"),
    (r'Authorization.*hardcoded', "Hardcoded Authorization header"),
]

py_files = []
for root, dirs, files in os.walk("."):
    dirs[:] = [d for d in dirs if d not in ["venv", "node_modules", "__pycache__", ".git"]]
    for f in files:
        if f.endswith(".py"):
            py_files.append(os.path.join(root, f))

found_issues = False
for filepath in py_files:
    try:
        content = open(filepath).read()
        for pattern, desc in DANGEROUS_PATTERNS:
            # Skip os.environ.get lines and comment lines
            for line in content.split("\n"):
                if re.search(pattern, line, re.IGNORECASE) and \
                   "os.environ" not in line and \
                   not line.strip().startswith("#") and \
                   "os.getenv" not in line:
                    warn(f"{desc} in {filepath}")
                    found_issues = True
    except Exception:
        pass

if not found_issues:
    ok("No hardcoded secrets found in source code")

# ── .env in git ───────────────────────────────────────────────
section("File Safety")
gitignore_ok = False
if os.path.exists(".gitignore"):
    gi_content = open(".gitignore").read()
    if ".env" in gi_content:
        gitignore_ok = True

if gitignore_ok:
    ok(".env is in .gitignore")
else:
    fail(".env is NOT in .gitignore — secrets could be committed to git!")

if os.path.exists(".env"):
    ok(".env file exists")
else:
    warn(".env not found — copy .env.example and fill in values")

# ── Summary ───────────────────────────────────────────────────
print(f"\n{BLUE}── Summary ──{NC}")
total = checks_passed + checks_failed
print(f"  Passed: {GREEN}{checks_passed}{NC}/{total}")
if warnings:
    print(f"  Warnings: {YELLOW}{warnings}{NC}")
if checks_failed > 0:
    print(f"  Failed: {RED}{checks_failed}{NC}/{total}")
    print(f"\n  {RED}⚠ Fix critical issues before deploying to production!{NC}\n")
    sys.exit(1)
elif warnings:
    print(f"\n  {YELLOW}⚠ Address warnings before production deploy.{NC}\n")
else:
    print(f"\n  {GREEN}✓ All checks passed! System looks secure.{NC}\n")
