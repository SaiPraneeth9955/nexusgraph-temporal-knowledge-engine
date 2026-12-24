"""Loopback API exposing graph reads, ingestion and local retrieval."""

from pathlib import Path
from threading import Lock
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .demo import ROOT
from .models import ModelError
from .retrieval import investigate
from .store import MAX_BYTES, Store, today


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=500)
    method: Literal["bm25", "dense", "hybrid", "iterative", "graph", "graph-hybrid"] = "graph"
    valid: str | None = None
    recorded: str | None = None
    generate: bool = False


class Document(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, max_length=96)
    title: str = Field(min_length=1, max_length=160)
    text: str = Field(min_length=1, max_length=MAX_BYTES)
    format: Literal["txt", "md"] = "md"
    source: str = Field(default="local", max_length=200)
    recorded: str | None = None


def create_app(path: Path) -> FastAPI:
    store = Store(path)
    model_lock = Lock()
    app = FastAPI(title="NexusGraph", version="0.1.0")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])

    @app.middleware("http")
    async def protect_requests(request: Request, next_handler):
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            origin = request.headers.get("origin")
            if origin and origin != str(request.base_url).rstrip("/"):
                return JSONResponse(status_code=403, content={"detail": "Cross-origin write blocked"})
            if request.method == "POST":
                if request.headers.get("content-type", "").split(";")[0] != "application/json":
                    return JSONResponse(status_code=415, content={"detail": "Expected JSON"})
                size = request.headers.get("content-length", "")
                if not size.isascii() or not size.isdecimal() or len(size) > 8:
                    return JSONResponse(status_code=411, content={"detail": "Content-Length required"})
                if int(size) > MAX_BYTES * 6 + 4096:
                    return JSONResponse(status_code=413, content={"detail": "Request exceeds limit"})
        return await next_handler(request)

    @app.get("/api/health")
    def health():
        return {"status": "ready", "mode": "local"}

    @app.get("/api/graph")
    def graph(valid: str | None = None, recorded: str | None = None, history: bool = False):
        try:
            return store.graph(valid, recorded, history=history)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

    @app.get("/api/documents")
    def documents():
        return store.documents()

    @app.get("/api/documents/{version}")
    def document(version: str):
        result = store.passage(version)
        if result is None:
            raise HTTPException(404, "Unknown source version")
        return result

    @app.post("/api/documents")
    def ingest(payload: Document):
        try:
            return store.ingest(payload.id, payload.title, payload.text,
                                payload.recorded or today(), payload.source)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

    @app.post("/api/query")
    def query(payload: Query):
        if not model_lock.acquire(blocking=False):
            raise HTTPException(429, "Another query is running")
        try:
            return investigate(store, **payload.model_dump())
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        except ModelError as error:
            raise HTTPException(503, str(error)) from error
        finally:
            model_lock.release()

    if (ROOT / "web").is_dir():
        app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="workbench")
    return app
