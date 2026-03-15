from __future__ import annotations

import json
from pathlib import Path


def test_submission_json_shape() -> None:
    path = Path("submission.json")
    assert path.exists(), "submission.json missing"
    data = json.loads(path.read_text(encoding="utf-8"))

    assert isinstance(data.get("testUserId"), str)
    assert isinstance(data.get("testConversation"), list)

    for msg in data["testConversation"]:
        assert "role" in msg and "content" in msg
        assert isinstance(msg["role"], str)
        assert isinstance(msg["content"], str)


def test_env_example_contains_required_keys() -> None:
    env_example = Path(".env.example").read_text(encoding="utf-8")
    for key in ["DB_PATH", "CHROMA_DB_PATH", "EMBEDDING_MODEL_NAME"]:
        assert key in env_example
