from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.circuit_breaker import CircuitBreaker, CircuitBreakerOpenError
from app.llm_service import call_llm_naive, call_llm_protected, llm_fallback

router = APIRouter()

llm_circuit = CircuitBreaker(failure_threshold=3, recovery_timeout=10.0)


class LLMRequest(BaseModel):
    prompt: str


@router.post("/summarize-naive")
async def summarize_naive(req: LLMRequest):
    try:
        text = await call_llm_naive(req.prompt)
        return {"response": text, "source": "llm"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"LLM service unavailable: {e}")


@router.post("/summarize")
async def summarize(req: LLMRequest):
    try:
        text = await llm_circuit.call(
            call_llm_protected,
            req.prompt,
            fallback=llm_fallback,
        )
        is_fallback = text.startswith("[Fallback]")
        return {
            "response": text,
            "source": "fallback" if is_fallback else "llm",
            "circuit_state": llm_circuit.state.value,
        }
    except CircuitBreakerOpenError as e:
        return {
            "response": str(e),
            "source": "circuit_breaker_rejected",
            "circuit_state": llm_circuit.state.value,
        }


@router.get("/circuit-status")
async def circuit_status():
    return {
        "state": llm_circuit.state.value,
        "failure_count": llm_circuit._failure_count,
        "failure_threshold": llm_circuit.failure_threshold,
        "recovery_timeout_seconds": llm_circuit.recovery_timeout,
    }


@router.post("/circuit-reset")
async def circuit_reset():
    llm_circuit.record_success()
    return {"state": llm_circuit.state.value, "message": "Circuit breaker reset to CLOSED"}
