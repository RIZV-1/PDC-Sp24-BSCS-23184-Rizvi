import httpx

LLM_API_URL = "http://localhost:9999/v1/completions"
LLM_TIMEOUT = 1.5


async def call_llm_naive(prompt: str) -> str:
    async with httpx.AsyncClient(timeout=httpx.Timeout(60.0)) as client:
        resp = await client.post(LLM_API_URL, json={"prompt": prompt})
        resp.raise_for_status()
        return resp.json().get("text", "")


async def call_llm_protected(prompt: str) -> str:
    async with httpx.AsyncClient(timeout=httpx.Timeout(LLM_TIMEOUT)) as client:
        resp = await client.post(LLM_API_URL, json={"prompt": prompt})
        resp.raise_for_status()
        return resp.json().get("text", "")


async def llm_fallback(prompt: str) -> str:
    return (
        "[Fallback] The AI summarization service is temporarily unavailable. "
        "Your request has been queued and will be processed shortly. "
        "Please try again in a few moments."
    )
