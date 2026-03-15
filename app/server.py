from __future__ import annotations

from fastapi import FastAPI, HTTPException, status

from app.database import init_db
from app.memory_schemas import (
    MemoryReadRequest,
    MemoryRetrieveByContextRequest,
    MemoryWriteRequest,
)
from app.services import MemoryService

app = FastAPI(title="AI Academic Advisor MCP Server", version="1.0.0")
service = MemoryService()


@app.on_event("startup")
def startup_event() -> None:
    init_db()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/tools")
def tools() -> dict:
    return {
        "tools": [
            {
                "name": "memory_write",
                "description": "Write conversation, preference, or milestone memory to persistent stores.",
            },
            {
                "name": "memory_read",
                "description": "Read structured memory entries from SQLite.",
            },
            {
                "name": "memory_retrieve_by_context",
                "description": "Semantic retrieval over memory using vector similarity.",
            },
        ]
    }


@app.post("/invoke/memory_write", status_code=status.HTTP_201_CREATED)
def invoke_memory_write(request: MemoryWriteRequest) -> dict:
    try:
        memory_id = service.memory_write(request.memory_type, request.data)
        return {"status": "success", "memory_id": memory_id}
    except Exception as exc:  # pragma: no cover - safety net
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/invoke/memory_read")
def invoke_memory_read(request: MemoryReadRequest) -> dict:
    try:
        results = service.memory_read(request.user_id, request.query_type, request.params)
        return {"results": results}
    except Exception as exc:  # pragma: no cover - safety net
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/invoke/memory_retrieve_by_context")
def invoke_memory_retrieve_by_context(request: MemoryRetrieveByContextRequest) -> dict:
    try:
        results = service.memory_retrieve_by_context(
            user_id=request.user_id,
            query_text=request.query_text,
            top_k=request.top_k,
        )
        return {"results": results}
    except Exception as exc:  # pragma: no cover - safety net
        raise HTTPException(status_code=400, detail=str(exc)) from exc
