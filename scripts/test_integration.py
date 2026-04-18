#!/usr/bin/env python3
"""
Integration test script — tests all services end-to-end.
Run after start-local.sh: python3 scripts/test_integration.py
"""
import asyncio
import httpx
import json
import sys
import time

BASE = "http://localhost"
SERVICES = {
    "auth": "http://localhost:8000",
    "planner": "http://localhost:8001",
    "research": "http://localhost:8002",
    "code": "http://localhost:8003",
    "data": "http://localhost:8004",
    "execution": "http://localhost:8005",
    "orchestrator": "http://localhost:8010",
}

GREEN = '\033[92m'
RED   = '\033[91m'
YELLOW= '\033[93m'
BLUE  = '\033[94m'
NC    = '\033[0m'
BOLD  = '\033[1m'

passed = 0
failed = 0


def ok(msg, detail=""):
    global passed
    passed += 1
    suffix = f" {YELLOW}({detail}){NC}" if detail else ""
    print(f"  {GREEN}✓{NC} {msg}{suffix}")


def fail(msg, detail=""):
    global failed
    failed += 1
    suffix = f" — {detail}" if detail else ""
    print(f"  {RED}✗{NC} {msg}{RED}{suffix}{NC}")


async def run_tests():
    print(f"\n{BOLD}{BLUE}=== AgentOS Integration Tests ==={NC}\n")
    token = None

    async with httpx.AsyncClient(timeout=30.0) as client:

        # ── Health checks ─────────────────────────────────────
        print(f"{BLUE}── Health Checks ──{NC}")
        for name, url in SERVICES.items():
            try:
                r = await client.get(f"{url}/health")
                data = r.json()
                if r.status_code == 200:
                    ok(f"{name:<15} {data.get('status', 'unknown')}", f"LLM={'connected' if data.get('llm_connected') else 'disconnected'}" if 'llm_connected' in data else "")
                else:
                    fail(f"{name:<15} HTTP {r.status_code}")
            except Exception as e:
                fail(f"{name:<15} unreachable", str(e)[:60])

        # ── Auth tests ────────────────────────────────────────
        print(f"\n{BLUE}── Authentication ──{NC}")
        try:
            r = await client.post(f"{SERVICES['auth']}/auth/login",
                json={"username": "admin", "password": "Admin@1234!"})
            if r.status_code == 200:
                data = r.json()
                token = data["access_token"]
                ok("Login (admin)", f"role={data['role']}")
            else:
                fail("Login (admin)", f"HTTP {r.status_code}")
        except Exception as e:
            fail("Login (admin)", str(e))

        try:
            r = await client.post(f"{SERVICES['auth']}/auth/login",
                json={"username": "wronguser", "password": "wrongpass"})
            if r.status_code == 401:
                ok("Invalid login rejected (401)")
            else:
                fail("Invalid login should be 401", f"got {r.status_code}")
        except Exception as e:
            fail("Invalid login test", str(e))

        if not token:
            print(f"\n  {RED}Cannot continue without auth token. Is auth service running?{NC}")
            return

        headers = {"Authorization": f"Bearer {token}"}

        # ── Rate limit check ──────────────────────────────────
        try:
            r = await client.get(f"{SERVICES['planner']}/card", headers=headers)
            if r.status_code == 200:
                ok("Agent card endpoint", r.json().get("name", "?"))
            else:
                fail("Agent card", f"HTTP {r.status_code}")
        except Exception as e:
            fail("Agent card", str(e))

        # ── Agent tests ───────────────────────────────────────
        print(f"\n{BLUE}── Agent Tests (quick tasks) ──{NC}")

        tests = [
            ("planner", "Break down: Build a hello world API", {}),
            ("research", "In one sentence: what is Python?", {"tool": "summarize"}),
            ("code", "Write a one-line Python hello world", {"language": "python", "action": "generate"}),
            ("data", "What SQL query counts rows in a table?", {"tool": "sql_generate"}),
            ("execution", "Plan how to list files in /tmp", {"tool": "workflow_trigger"}),
        ]

        for agent, task, ctx in tests:
            start = time.time()
            try:
                r = await client.post(
                    f"{SERVICES[agent]}/run",
                    json={"task": task, "context": ctx},
                    headers=headers,
                    timeout=90.0,
                )
                dur = (time.time() - start) * 1000
                if r.status_code == 200:
                    data = r.json()
                    if data.get("success"):
                        ok(f"{agent:<12} /run", f"{dur:.0f}ms")
                    else:
                        fail(f"{agent:<12} /run returned success=false", data.get("error", "")[:80])
                else:
                    fail(f"{agent:<12} /run", f"HTTP {r.status_code}")
            except httpx.TimeoutException:
                fail(f"{agent:<12} /run", "timeout (LLM may be slow)")
            except Exception as e:
                fail(f"{agent:<12} /run", str(e)[:60])

        # ── Orchestrator test ─────────────────────────────────
        print(f"\n{BLUE}── Orchestrator End-to-End ──{NC}")
        start = time.time()
        try:
            r = await client.post(
                f"{SERVICES['orchestrator']}/run",
                json={"query": "What is 2 + 2? Answer in one sentence.", "parallel": False},
                headers=headers,
                timeout=120.0,
            )
            dur = (time.time() - start) * 1000
            if r.status_code == 200:
                data = r.json()
                if data.get("success"):
                    agents = data.get("agents_used", [])
                    ok("Orchestrator /run", f"{dur:.0f}ms | agents={agents}")
                    ok("Final answer received", data.get("final_answer", "")[:80])
                else:
                    fail("Orchestrator returned success=false")
            else:
                fail("Orchestrator /run", f"HTTP {r.status_code}")
        except httpx.TimeoutException:
            fail("Orchestrator /run", "timeout (LLM may be loading)")
        except Exception as e:
            fail("Orchestrator /run", str(e)[:80])

        # ── Agent status ──────────────────────────────────────
        print(f"\n{BLUE}── Orchestrator: Agent Status ──{NC}")
        try:
            r = await client.get(f"{SERVICES['orchestrator']}/agents/status", headers=headers)
            if r.status_code == 200:
                statuses = r.json()
                for name, status in statuses.items():
                    st = status.get("status", "unknown")
                    if st == "healthy":
                        ok(f"{name:<12} {st}")
                    else:
                        fail(f"{name:<12} {st}", status.get("error", "")[:60])
            else:
                fail("Agent status check", f"HTTP {r.status_code}")
        except Exception as e:
            fail("Agent status check", str(e))

    # ── Summary ───────────────────────────────────────────────
    total = passed + failed
    print(f"\n{BLUE}── Summary ──{NC}")
    print(f"  {GREEN}Passed:{NC} {passed}/{total}")
    if failed > 0:
        print(f"  {RED}Failed:{NC} {failed}/{total}")
        print(f"\n  {YELLOW}Some tests failed. Check service logs in /tmp/agent-logs/{NC}\n")
        sys.exit(1)
    else:
        print(f"\n  {GREEN}✓ All tests passed!{NC}\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
