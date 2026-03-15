from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    db_path: str
    chroma_db_path: str
    embedding_model_name: str
    api_host: str
    api_port: int



def get_settings() -> Settings:
    db_path = os.getenv("DB_PATH", "/app/data/advisor_memory.db")
    chroma_db_path = os.getenv("CHROMA_DB_PATH", "/app/data/chroma_db")
    embedding_model_name = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")
    api_host = os.getenv("API_HOST", "0.0.0.0")
    api_port = int(os.getenv("API_PORT", "8000"))
    return Settings(
        db_path=db_path,
        chroma_db_path=chroma_db_path,
        embedding_model_name=embedding_model_name,
        api_host=api_host,
        api_port=api_port,
    )
