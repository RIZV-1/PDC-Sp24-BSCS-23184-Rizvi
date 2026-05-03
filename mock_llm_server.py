import argparse
import asyncio
from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn

app = FastAPI()
MODE = "healthy"


class CompletionRequest(BaseModel):
    prompt: str


@app.post("/v1/completions")
async def completions(req: CompletionRequest):
    if MODE == "slow":
        await asyncio.sleep(30)
        return {"text": f"(delayed) Summary of: {req.prompt}"}
    elif MODE == "down":
        await asyncio.sleep(120)
    else:
        return {"text": f"Summary of: {req.prompt}"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["healthy", "slow", "down"], default="healthy")
    parser.add_argument("--port", type=int, default=9999)
    args = parser.parse_args()
    MODE = args.mode
    print(f"Mock LLM server starting in [{MODE}] mode on port {args.port}")
    uvicorn.run(app, host="0.0.0.0", port=args.port)
