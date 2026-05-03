Syed Abir Hussain Rizvi – BSCS-23184

# PDC-Sp24-BSCS-23184-Rizvi

**Course:** Parallel and Distributed Computing (PDC)  
**Assignment:** Building Resilient Distributed Systems  
**Chosen Problem:** Problem 3 – Fault Tolerance (Circuit Breaker Pattern)

---

## Project Overview

StudySync is a FastAPI-based ed-tech backend that demonstrates three distributed systems problems and their fixes:

1. **Synchronization** – Lost Update anomaly solved with Optimistic Locking (versioned documents)  
2. **Coordination** – Dropped Clerk webhooks solved with idempotency keys  
3. **Fault Tolerance** – LLM API timeout solved with the Circuit Breaker pattern *(fully implemented & demoed)*

## Tech Stack

- **Backend:** Python 3.11+, FastAPI, SQLAlchemy (async), SQLite
- **HTTP Client:** httpx (async)
- **Testing:** pytest, pytest-asyncio

---

## Setup & Installation

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/PDC-Sp24-BSCS-23184-Rizvi.git
cd PDC-Sp24-BSCS-23184-Rizvi

# 2. Create a virtual environment
python -m venv venv
source venv/bin/activate      # Linux/Mac
venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt
```

## Running the Application

```bash
# Start the StudySync API server
uvicorn app.main:app --port 8000 --reload
```

## Running Tests

```bash
# Unit tests for the Circuit Breaker
pytest tests/test_circuit_breaker.py -v
```

## Running the Full Demo (Before/After)

This demo shows the naive endpoint **blocking** when the LLM is down, and the circuit-breaker endpoint **failing fast** with an instant fallback.

**Terminal 1 – Start the mock LLM in "down" mode:**
```bash
python mock_llm_server.py --mode down
```

**Terminal 2 – Start the StudySync API:**
```bash
uvicorn app.main:app --port 8000
```

**Terminal 3 – Run the demo script:**
```bash
python demo.py
```

### What the Demo Shows

| Step | Naive Endpoint | Circuit Breaker Endpoint |
|------|---------------|-------------------------|
| LLM is down | Blocks for 5-60 seconds, returns 503 | Tries a few times, then circuit **opens** |
| After circuit opens | Still blocks every request | Returns fallback response **instantly** (<50ms) |
| Other users | All blocked waiting | Unaffected – fallback is served |

## Custom Header Verification

Every API response includes the required header:

```
X-Student-ID: BSCS-23184
```

You can verify with:
```bash
curl -I http://localhost:8000/health
```

## Project Structure

```
├── app/
│   ├── main.py              # FastAPI app + X-Student-ID middleware
│   ├── database.py          # Async SQLAlchemy setup
│   ├── models.py            # DB models (Document, UserSubscription, LLMRequest)
│   ├── circuit_breaker.py   # Circuit Breaker pattern implementation
│   ├── llm_service.py       # LLM call functions (naive + protected + fallback)
│   └── routers/
│       ├── documents.py     # Document CRUD with optimistic locking
│       ├── webhooks.py      # Clerk webhook handler with idempotency
│       └── llm.py           # LLM endpoints (naive vs. circuit-breaker)
├── tests/
│   └── test_circuit_breaker.py  # Unit tests for circuit breaker
├── mock_llm_server.py       # Configurable mock LLM API
├── demo.py                  # Full before/after demo script
├── requirements.txt
└── README.md
```
