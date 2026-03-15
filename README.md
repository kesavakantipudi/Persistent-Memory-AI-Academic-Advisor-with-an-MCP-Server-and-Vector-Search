# Persistent-Memory AI Academic Advisor (MCP + SQLite + ChromaDB)

This project implements a containerized Memory, Control, and Process (MCP) memory backend for an AI academic advisor. The MCP server exposes memory tools over HTTP, persists structured memory in SQLite, and performs semantic retrieval with ChromaDB and sentence-transformers embeddings.

To keep container startup reliable in constrained environments, the server automatically falls back to a deterministic lightweight embedding function when `sentence-transformers` is not installed. This keeps semantic retrieval functional while preserving the same MCP tool contract.

## Architecture

- `Process`: The advisor agent (example client in `app/agent_client.py`)
- `Control`: Tool-invocation logic in the MCP server endpoints
- `Memory`:
  - Structured store: SQLite via SQLAlchemy (`conversations`, `user_preferences`, `milestones`)
  - Vector store: ChromaDB for semantic retrieval

Architecture diagrams: `docs/memory_architecture.svg`, `docs/memory_architecture.png`

## Project Layout

- `docker-compose.yml`: service orchestration
- `.env.example`: required environment variables
- `mcp_server/Dockerfile`: MCP server image
- `mcp_server/requirements.txt`: Python dependencies
- `app/server.py`: FastAPI server exposing MCP tools
- `app/memory_schemas.py`: Pydantic v2 schemas
- `app/db_models.py`: SQLAlchemy models
- `app/database.py`: DB engine/session setup
- `app/vector_store.py`: ChromaDB and embedding integration
- `app/services.py`: memory tool implementation
- `app/agent_client.py`: sample tool-using advisor agent client
- `submission.json`: fixed evaluation data
- `scripts/verify_requirements.py`: one-shot runtime verification for core API/database checks
- `tests/test_submission_contract.py`: static checks for submission metadata files

## Environment

Copy `.env.example` to `.env` and adjust values if needed.

Required variables:

- `DB_PATH`
- `CHROMA_DB_PATH`
- `EMBEDDING_MODEL_NAME`

## Run

```bash
docker-compose up --build
```

This starts:

- `mcp_server`: FastAPI MCP memory tool server

Optional process client (outside compose default):

```bash
python -m app.agent_client demo_user "I want to build a study plan for data science."
```

Server will be available at `http://localhost:8000`.

## API Endpoints

### Health Check

- `GET /health`
- Response:

```json
{"status": "ok"}
```

### Tools Discovery

- `GET /tools`
- Returns tool metadata including:
  - `memory_write`
  - `memory_read`
  - `memory_retrieve_by_context`

### Invoke `memory_write`

- `POST /invoke/memory_write`

Conversation example:

```json
{
  "memory_type": "conversation",
  "data": {
    "user_id": "test_user_01",
    "turn_id": 1,
    "role": "user",
    "content": "I want to learn about computer graphics."
  }
}
```

### Invoke `memory_read`

- `POST /invoke/memory_read`

```json
{
  "user_id": "test_user_01",
  "query_type": "last_n_turns",
  "params": {"n": 5}
}
```

### Invoke `memory_retrieve_by_context`

- `POST /invoke/memory_retrieve_by_context`

```json
{
  "user_id": "test_user_02",
  "query_text": "What subjects does the student find interesting?",
  "top_k": 1
}
```

## Local Verification Snippets

```bash
curl -s http://localhost:8000/health
curl -s http://localhost:8000/tools
```

```bash
curl -s -X POST http://localhost:8000/invoke/memory_write \
  -H "Content-Type: application/json" \
  -d '{"memory_type":"conversation","data":{"user_id":"test_user_01","turn_id":1,"role":"user","content":"I want to learn about computer graphics."}}'
```

```bash
curl -s -X POST http://localhost:8000/invoke/memory_read \
  -H "Content-Type: application/json" \
  -d '{"user_id":"test_user_01","query_type":"last_n_turns","params":{"n":5}}'
```

Run automated runtime checks after services are up:

```bash
python scripts/verify_requirements.py
```

If your MCP server is exposed on a different port, set `BASE_URL`:

```bash
BASE_URL=http://localhost:8001 python scripts/verify_requirements.py
```

Run static tests:

```bash
python -m pytest -q
```

## Notes

- `memory_write` is idempotent for conversations by `(user_id, turn_id)`.
- Text memories are indexed in ChromaDB using the same embedding model for write and query.
- Data persists via mounted `./data` volume.

## Submission Checklist

- [x] `docker-compose.yml` exists at repository root and defines `mcp_server` with healthcheck.
- [x] `.env.example` exists and includes `DB_PATH`, `CHROMA_DB_PATH`, `EMBEDDING_MODEL_NAME`.
- [x] Pydantic memory schemas exist (`Conversation`, `UserPreferences`, `Milestone`).
- [x] SQLAlchemy models create required SQLite tables (`conversations`, `user_preferences`, `milestones`).
- [x] MCP endpoints are implemented:
  - `GET /health`
  - `GET /tools`
  - `POST /invoke/memory_write`
  - `POST /invoke/memory_read`
  - `POST /invoke/memory_retrieve_by_context`
- [x] Text memories are embedded and indexed into ChromaDB.
- [x] `submission.json` exists with required evaluation structure.
- [x] Architecture diagram exists in docs (`memory_architecture.png` and `memory_architecture.svg`).

## Final Validation Run

Use this sequence immediately before submission:

```bash
docker compose up --build -d
python -m pytest -q
python scripts/verify_requirements.py
```

Expected quick checks:

- `GET /health` returns `{"status":"ok"}`.
- `GET /tools` lists all 3 required tools.
- `memory_write` returns HTTP 201.
- `memory_read` returns previously written turn(s).
- `memory_retrieve_by_context` returns relevant memory for query.
