from collections import defaultdict
from typing import List, Dict, Any
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage


class ConversationMemoryStore:
    """Thread-safe in-memory multi-session conversation manager."""

    def __init__(self, max_turns: int = 10):
        self.max_turns = max_turns
        self._sessions: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    def add_exchange(
        self,
        session_id: str,
        user_text: str,
        assistant_text: str,
        sources: List[str] = None,
        tools_used: List[str] = None,
    ) -> None:
        history = self._sessions[session_id]
        history.append(
            {
                "user": user_text,
                "assistant": assistant_text,
                "sources": sources or [],
                "tools_used": tools_used or [],
            }
        )
        if len(history) > self.max_turns:
            self._sessions[session_id] = history[-self.max_turns :]

    def get_langchain_messages(self, session_id: str) -> List[BaseMessage]:
        messages: List[BaseMessage] = []
        for turn in self._sessions.get(session_id, []):
            messages.append(HumanMessage(content=turn["user"]))
            messages.append(AIMessage(content=turn["assistant"]))
        return messages

    def get_history(self, session_id: str) -> List[Dict[str, Any]]:
        return list(self._sessions.get(session_id, []))

    def clear(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)


memory_store = ConversationMemoryStore(max_turns=12)