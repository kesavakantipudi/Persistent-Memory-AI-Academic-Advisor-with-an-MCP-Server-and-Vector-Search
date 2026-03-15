from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy import desc, select

from app.database import get_session
from app.db_models import ConversationORM, MilestoneORM, UserPreferencesORM
from app.memory_schemas import Conversation, Milestone, UserPreferences
from app.vector_store import VectorStore


class MemoryService:
    def __init__(self) -> None:
        self._vector_store: VectorStore | None = None

    @property
    def vector_store(self) -> VectorStore:
        # Lazy initialization keeps server startup fast for health checks.
        if self._vector_store is None:
            self._vector_store = VectorStore()
        return self._vector_store

    def memory_write(self, memory_type: str, data: Dict[str, Any]) -> str:
        with get_session() as session:
            if memory_type == "conversation":
                payload = Conversation(**data)
                existing = session.execute(
                    select(ConversationORM).where(
                        ConversationORM.user_id == payload.user_id,
                        ConversationORM.turn_id == payload.turn_id,
                    )
                ).scalar_one_or_none()

                if existing:
                    existing.role = payload.role
                    existing.content = payload.content
                    existing.timestamp = payload.timestamp
                    session.flush()
                    row = existing
                else:
                    row = ConversationORM(
                        user_id=payload.user_id,
                        turn_id=payload.turn_id,
                        role=payload.role,
                        content=payload.content,
                        timestamp=payload.timestamp,
                    )
                    session.add(row)
                    session.flush()

                self.vector_store.add_text(
                    doc_id=f"conversation:{payload.user_id}:{payload.turn_id}",
                    text=payload.content,
                    metadata={
                        "memory_type": "conversation",
                        "user_id": payload.user_id,
                        "turn_id": payload.turn_id,
                        "sqlite_id": row.id,
                        "role": payload.role,
                    },
                )
                session.commit()
                return f"conversation:{row.id}"

            if memory_type == "preference":
                payload = UserPreferences(**data)
                existing = session.get(UserPreferencesORM, payload.user_id)
                if existing:
                    existing.preferences = payload.preferences
                    row = existing
                else:
                    row = UserPreferencesORM(user_id=payload.user_id, preferences=payload.preferences)
                    session.add(row)
                session.commit()
                return f"preference:{row.user_id}"

            if memory_type == "milestone":
                payload = Milestone(**data)
                row = MilestoneORM(
                    user_id=payload.user_id,
                    milestone_id=payload.milestone_id,
                    description=payload.description,
                    status=payload.status,
                    date_achieved=payload.date_achieved,
                )
                session.add(row)
                session.flush()

                self.vector_store.add_text(
                    doc_id=f"milestone:{payload.user_id}:{payload.milestone_id}",
                    text=payload.description,
                    metadata={
                        "memory_type": "milestone",
                        "user_id": payload.user_id,
                        "milestone_id": payload.milestone_id,
                        "sqlite_id": row.id,
                        "status": payload.status,
                    },
                )
                session.commit()
                return f"milestone:{row.id}"

        raise ValueError(f"Unsupported memory_type: {memory_type}")

    def memory_read(self, user_id: str, query_type: str, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        with get_session() as session:
            if query_type == "last_n_turns":
                n = int(params.get("n", 5))
                rows = session.execute(
                    select(ConversationORM)
                    .where(ConversationORM.user_id == user_id)
                    .order_by(desc(ConversationORM.turn_id))
                    .limit(n)
                ).scalars()
                return [
                    {
                        "user_id": r.user_id,
                        "turn_id": r.turn_id,
                        "role": r.role,
                        "content": r.content,
                        "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                    }
                    for r in rows
                ]

            if query_type == "preferences":
                row = session.get(UserPreferencesORM, user_id)
                if not row:
                    return []
                return [{"user_id": row.user_id, "preferences": row.preferences}]

            if query_type == "milestones":
                rows = session.execute(
                    select(MilestoneORM).where(MilestoneORM.user_id == user_id)
                ).scalars()
                return [
                    {
                        "user_id": r.user_id,
                        "milestone_id": r.milestone_id,
                        "description": r.description,
                        "status": r.status,
                        "date_achieved": r.date_achieved.isoformat() if r.date_achieved else None,
                    }
                    for r in rows
                ]

        raise ValueError(f"Unsupported query_type: {query_type}")

    def memory_retrieve_by_context(self, user_id: str, query_text: str, top_k: int) -> List[Dict[str, Any]]:
        return self.vector_store.query(query_text=query_text, user_id=user_id, top_k=top_k)
