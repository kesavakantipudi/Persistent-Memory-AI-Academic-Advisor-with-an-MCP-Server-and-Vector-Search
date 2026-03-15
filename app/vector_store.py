from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List
import hashlib
import re

import chromadb
import numpy as np

from app.config import get_settings


class VectorStore:
    def __init__(self) -> None:
        settings = get_settings()
        chroma_path = Path(settings.chroma_db_path)
        chroma_path.mkdir(parents=True, exist_ok=True)

        self.embedding_model_name = settings.embedding_model_name
        self.model = None
        try:
            # Optional fast path: use sentence-transformers if available in the runtime.
            from sentence_transformers import SentenceTransformer  # type: ignore

            self.model = SentenceTransformer(self.embedding_model_name)
        except Exception:
            self.model = None
        self.client = chromadb.PersistentClient(path=str(chroma_path))
        self.collection = self.client.get_or_create_collection(name="advisor_memories")

    def _hash_embedding(self, text: str, dim: int = 384) -> List[float]:
        # Lightweight deterministic text embedding for environments without torch.
        vec = np.zeros(dim, dtype=np.float32)
        raw_tokens = re.findall(r"[a-zA-Z0-9]+", text.lower())
        stopwords = {
            "the",
            "a",
            "an",
            "and",
            "or",
            "to",
            "of",
            "in",
            "on",
            "for",
            "is",
            "are",
            "was",
            "were",
            "what",
            "does",
            "find",
            "student",
        }

        tokens: List[str] = []
        for token in raw_tokens:
            if token in stopwords:
                continue
            if token.endswith("ing") and len(token) > 5:
                token = token[:-3]
            elif token.endswith("ed") and len(token) > 4:
                token = token[:-2]
            elif token.endswith("s") and len(token) > 4:
                token = token[:-1]
            if token == "interesting":
                token = "interest"
            tokens.append(token)

        if not tokens:
            return vec.tolist()

        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "little") % dim
            sign = 1.0 if (digest[4] % 2 == 0) else -1.0
            vec[idx] += sign

        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec /= norm
        return vec.tolist()

    def _embed_text(self, text: str) -> List[float]:
        if self.model is not None:
            return self.model.encode([text], normalize_embeddings=True).tolist()[0]
        return self._hash_embedding(text)

    def add_text(self, *, doc_id: str, text: str, metadata: Dict[str, Any]) -> None:
        embedding = self._embed_text(text)
        self.collection.upsert(
            ids=[doc_id],
            documents=[text],
            metadatas=[metadata],
            embeddings=[embedding],
        )

    def query(self, *, query_text: str, user_id: str, top_k: int) -> List[Dict[str, Any]]:
        query_embedding = self._embed_text(query_text)
        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where={"user_id": user_id},
            include=["documents", "metadatas", "distances"],
        )

        docs = result.get("documents", [[]])[0]
        metas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        output: List[Dict[str, Any]] = []
        for doc, meta, distance in zip(docs, metas, distances):
            score = 1.0 / (1.0 + float(distance))
            output.append({"content": doc, "metadata": meta, "score": round(score, 6)})
        return output

    def count(self) -> int:
        return self.collection.count()
