from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

import requests

try:
    import chromadb  # type: ignore
except Exception:  # pragma: no cover - optional host dependency
    chromadb = None

BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")
DB_FILE = Path("data/advisor_memory.db")
CHROMA_DIR = Path("data/chroma_db")
HTTP_TIMEOUT = 120


def assert_true(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


# 5: health endpoint
health = requests.get(f"{BASE_URL}/health", timeout=HTTP_TIMEOUT)
assert_true(health.status_code == 200, "GET /health did not return 200")
assert_true(health.json() == {"status": "ok"}, "GET /health payload mismatch")

# 6: tools endpoint
tools = requests.get(f"{BASE_URL}/tools", timeout=HTTP_TIMEOUT)
assert_true(tools.status_code == 200, "GET /tools did not return 200")
tool_names = {tool["name"] for tool in tools.json().get("tools", [])}
assert_true(
    {"memory_write", "memory_read", "memory_retrieve_by_context"}.issubset(tool_names),
    "GET /tools missing required tools",
)

# 7: memory_write
count_before = None
if chromadb is not None:
    chroma_client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = chroma_client.get_or_create_collection(name="advisor_memories")
    count_before = collection.count()

write_payload = {
    "memory_type": "conversation",
    "data": {
        "user_id": "test_user_01",
        "turn_id": 1,
        "role": "user",
        "content": "I want to learn about computer graphics.",
    },
}
write_resp = requests.post(
    f"{BASE_URL}/invoke/memory_write", json=write_payload, timeout=HTTP_TIMEOUT
)
assert_true(write_resp.status_code == 201, "memory_write did not return 201")
if chromadb is not None and count_before is not None:
    count_after = collection.count()
    assert_true(
        count_after >= count_before + 1,
        "Vector collection count did not increase after text memory write",
    )

# 8: memory_read
read_payload = {
    "user_id": "test_user_01",
    "query_type": "last_n_turns",
    "params": {"n": 5},
}
read_resp = requests.post(
    f"{BASE_URL}/invoke/memory_read", json=read_payload, timeout=HTTP_TIMEOUT
)
assert_true(read_resp.status_code == 200, "memory_read did not return 200")
results = read_resp.json().get("results", [])
assert_true(any(r.get("content") == write_payload["data"]["content"] for r in results), "memory_read missing written turn")

# 10: semantic retrieval
for idx, text in enumerate(
    [
        "The student mentioned an interest in quantum physics.",
        "The student dislikes 8 AM classes.",
    ],
    start=1,
):
    resp = requests.post(
        f"{BASE_URL}/invoke/memory_write",
        json={
            "memory_type": "conversation",
            "data": {
                "user_id": "test_user_02",
                "turn_id": idx,
                "role": "user",
                "content": text,
            },
        },
        timeout=HTTP_TIMEOUT,
    )
    assert_true(resp.status_code == 201, "Failed to seed semantic retrieval data")

retrieve_resp = requests.post(
    f"{BASE_URL}/invoke/memory_retrieve_by_context",
    json={
        "user_id": "test_user_02",
        "query_text": "What subjects does the student find interesting?",
        "top_k": 1,
    },
    timeout=HTTP_TIMEOUT,
)
assert_true(retrieve_resp.status_code == 200, "memory_retrieve_by_context did not return 200")
retrieved = retrieve_resp.json().get("results", [])
assert_true(len(retrieved) > 0, "Semantic retrieval returned no results")
assert_true(
    "quantum physics" in retrieved[0].get("content", "").lower(),
    "Top semantic result is not the expected memory",
)

# 4: sqlite existence and schema
assert_true(DB_FILE.exists(), f"SQLite DB file not found at {DB_FILE}")
with sqlite3.connect(DB_FILE) as conn:
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    table_names = {row[0] for row in cursor.fetchall()}
    for required in ["conversations", "user_preferences", "milestones"]:
        assert_true(required in table_names, f"Missing SQLite table: {required}")

summary = {
    "status": "ok",
    "checked": [
        "health endpoint",
        "tools endpoint",
        "memory_write",
        "memory_read",
        "memory_retrieve_by_context",
        "sqlite tables",
    ],
}
if chromadb is not None:
    summary["checked"].append("vector count growth")
else:
    summary["checked"].append("vector count growth (skipped: chromadb not installed on host)")
print(json.dumps(summary, indent=2))
