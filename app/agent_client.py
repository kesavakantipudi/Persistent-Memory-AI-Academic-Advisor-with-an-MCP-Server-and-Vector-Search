from __future__ import annotations

import itertools
import os
import sys
from typing import Dict, List

import requests

MCP_BASE_URL = os.getenv("MCP_BASE_URL", "http://localhost:8000")


class AdvisorAgent:
    """Simple agent loop that persists and retrieves memory through MCP tools."""

    def __init__(self, user_id: str) -> None:
        self.user_id = user_id
        self.turn_counter = itertools.count(start=1)

    def _write_conversation_turn(self, role: str, content: str, turn_id: int) -> None:
        requests.post(
            f"{MCP_BASE_URL}/invoke/memory_write",
            json={
                "memory_type": "conversation",
                "data": {
                    "user_id": self.user_id,
                    "turn_id": turn_id,
                    "role": role,
                    "content": content,
                },
            },
            timeout=20,
        ).raise_for_status()

    def _retrieve_context(self, query_text: str) -> List[Dict]:
        response = requests.post(
            f"{MCP_BASE_URL}/invoke/memory_retrieve_by_context",
            json={
                "user_id": self.user_id,
                "query_text": query_text,
                "top_k": 3,
            },
            timeout=20,
        )
        response.raise_for_status()
        return response.json().get("results", [])

    def respond(self, user_message: str) -> str:
        turn_id = next(self.turn_counter)
        self._write_conversation_turn("user", user_message, turn_id)

        retrieved = self._retrieve_context(user_message)
        if retrieved:
            memory_hint = retrieved[0]["content"]
            answer = (
                "I found a relevant memory: "
                f"'{memory_hint}'. Based on that, here is guidance: break your goal into weekly study blocks "
                "and align classes with your long-term major plan."
            )
        else:
            answer = (
                "Let us start building your academic plan. Tell me your preferred subjects, target major, "
                "and current coursework."
            )

        self._write_conversation_turn("assistant", answer, turn_id + 100000)
        return answer


def main() -> int:
    if len(sys.argv) < 3:
        print("Usage: python -m app.agent_client <user_id> <message>")
        return 1

    user_id = sys.argv[1]
    message = " ".join(sys.argv[2:])
    agent = AdvisorAgent(user_id=user_id)
    print(agent.respond(message))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
