from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import documents, webhooks, llm

STUDENT_ID = "BSCS-23184"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="StudySync API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_student_id_header(request: Request, call_next):
    response: Response = await call_next(request)
    response.headers["X-Student-ID"] = STUDENT_ID
    return response


app.include_router(documents.router, prefix="/api/documents", tags=["Documents"])
app.include_router(webhooks.router, prefix="/api/webhooks", tags=["Webhooks"])
app.include_router(llm.router, prefix="/api/llm", tags=["LLM"])


@app.get("/")
async def root():
    return {"message": "StudySync API is running", "student_id": STUDENT_ID}


@app.get("/health")
async def health():
    return {"status": "ok"}
