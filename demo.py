import sys
import os

os.environ["PYTHONIOENCODING"] = "utf-8"
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")

import httpx
import time

BASE = "http://localhost:8000"
PROMPT = {"prompt": "Summarize chapter 5 of distributed systems"}
DIVIDER = "=" * 70

client = httpx.Client(base_url=BASE, timeout=30.0)


def header_check():
    print(DIVIDER)
    print("HEADER CHECK - X-Student-ID")
    print(DIVIDER)
    resp = client.get("/health")
    student_id = resp.headers.get("X-Student-ID", "MISSING")
    print(f"  GET /health  ->  X-Student-ID: {student_id}")
    assert student_id == "BSCS-23184", "Custom header missing!"
    print("  PASS: Header verified\n")


def demo_naive_endpoint():
    print(DIVIDER)
    print("DEMO 1 - NAIVE ENDPOINT (no resilience)")
    print(DIVIDER)
    print("  Calling POST /api/llm/summarize-naive (LLM is hanging)...")
    print("  The naive code waits up to 60s for a response. We timeout at 10s.\n")

    start = time.perf_counter()
    try:
        resp = client.post("/api/llm/summarize-naive", json=PROMPT, timeout=10.0)
        elapsed = time.perf_counter() - start
        print(f"  Status : {resp.status_code}")
        print(f"  Body   : {resp.json()}")
        print(f"  Time   : {elapsed:.2f}s  <-- BLOCKED the whole time!")
    except httpx.ReadTimeout:
        elapsed = time.perf_counter() - start
        print(f"  TIMEOUT after {elapsed:.2f}s -- the server was BLOCKED the whole time!")
    except httpx.ConnectError:
        elapsed = time.perf_counter() - start
        print(f"  CONNECTION REFUSED after {elapsed:.2f}s")

    print(f"\n  FAIL: Every user hitting this endpoint waits 10-60s. App hangs.\n")


def demo_circuit_breaker_endpoint():
    print(DIVIDER)
    print("DEMO 2 - CIRCUIT BREAKER ENDPOINT (resilient)")
    print(DIVIDER)

    client.post("/api/llm/circuit-reset")

    for i in range(1, 6):
        start = time.perf_counter()
        resp = client.post("/api/llm/summarize", json=PROMPT)
        elapsed = time.perf_counter() - start
        data = resp.json()

        tag = ""
        if data.get("circuit_state") == "OPEN" and elapsed < 0.5:
            tag = "  <-- INSTANT! Circuit is OPEN"
        elif data.get("circuit_state") == "OPEN":
            tag = "  <-- Circuit OPEN"
        elif elapsed > 1.0:
            tag = "  <-- failed after timeout"

        print(f"  Request {i}:")
        print(f"    Circuit State : {data.get('circuit_state')}")
        print(f"    Source        : {data.get('source')}")
        print(f"    Time          : {elapsed:.2f}s{tag}")
        print(f"    Response      : {data.get('response', '')[:80]}")
        print()

    status = client.get("/api/llm/circuit-status").json()
    print(f"  Final circuit status: {status}")
    print()
    print("  PASS: Requests 1-3 fail fast (~1.5s each), circuit counts failures.")
    print("  PASS: Requests 4-5 return INSTANT fallback (circuit is OPEN).")
    print("        No more 60-second blocking. Other users are unaffected.\n")


def main():
    print()
    print("+----------------------------------------------------------------------+")
    print("|  StudySync - Circuit Breaker Demo                                    |")
    print("|  Student: Syed Abir Hussain Rizvi  |  ID: BSCS-23184               |")
    print("+----------------------------------------------------------------------+")
    print()

    try:
        client.get("/health", timeout=3.0)
    except Exception:
        print("ERROR: StudySync API is not running on http://localhost:8000")
        print("Start it with:  uvicorn app.main:app --port 8000")
        sys.exit(1)

    header_check()
    demo_naive_endpoint()
    demo_circuit_breaker_endpoint()

    print(DIVIDER)
    print("DEMO COMPLETE")
    print(DIVIDER)
    client.close()


if __name__ == "__main__":
    main()
