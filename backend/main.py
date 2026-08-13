from contextlib import asynccontextmanager
from uuid import uuid4
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from backend.api.routes import router
from backend.plugins.registry import registry
from backend.core.config import settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.llm_provider in {"openai_compatible", "groq"} and (not settings.llm_api_key or not settings.llm_model):
        raise RuntimeError("LLM_API_KEY and LLM_MODEL are required for the configured LLM provider")
    registry.discover()
    yield

app = FastAPI(title="Exaqube Discord Analytics", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])
app.include_router(router, prefix="/api")

@app.exception_handler(Exception)
async def safe_error(_: Request, __: Exception) -> JSONResponse:
    trace_id = str(uuid4())
    return JSONResponse(status_code=500, content={"error": {"code": "INTERNAL_ERROR", "message": "Unexpected server error", "details": {}}, "trace_id": trace_id})
