import json
from typing import Dict, Any, List
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
from langgraph.prebuilt import create_react_agent

from src.prompts import AGENT_SYSTEM_PROMPT
from src.rag import get_llm
from src.tools import AGENT_TOOLS
from src.memory import memory_store
from src.embeddings import search_policy


class TravelPolicyAssistantService:
    """AI Service Layer separating Flask HTTP routing from LangGraph Agent + RAG + Tools."""

    def __init__(self):
        self._agent = None

    def _get_agent(self):
        if self._agent is None:
            llm = get_llm(temperature=0.0)
            self._agent = create_react_agent(llm, AGENT_TOOLS)
        return self._agent

    def ask(
        self,
        question: str,
        employee_id: str = "",
        session_id: str = "default",
        category_filter: str = "",
    ) -> Dict[str, Any]:
        clean_q = (question or "").strip()
        if not clean_q:
            return {
                "success": False,
                "error": "Please enter a question before submitting.",
                "answer": "",
                "sources": [],
                "tools_used": [],
                "retrieved_chunks": [],
                "history": memory_store.get_history(session_id),
            }

        emp_clean = (employee_id or "").strip().upper()
        prior_messages = memory_store.get_langchain_messages(session_id)

        context_prefix = ""
        if emp_clean:
            context_prefix = (
                f"[Active Employee Context: {emp_clean} — apply this ID ONLY if the question is personal "
                f"(e.g., 'Can I take...', 'Am I eligible...') and no other Employee ID is mentioned in the question.]\n"
            )
        if category_filter:
            context_prefix += f"[Preferred Policy Category Filter: {category_filter}]\n"

        messages = [
            SystemMessage(content=AGENT_SYSTEM_PROMPT),
            *prior_messages,
            HumanMessage(content=f"{context_prefix}{clean_q}"),
        ]

        try:
            agent = self._get_agent()
            result = agent.invoke({"messages": messages})
            new_msgs = result["messages"][len(messages) :]

            final_answer = ""
            tools_used: List[Dict[str, Any]] = []
            sources: List[str] = []
            retrieved_chunks: List[Dict[str, Any]] = []

            for msg in new_msgs:
                if isinstance(msg, ToolMessage):
                    t_name = msg.name or "tool"
                    raw_content = msg.content if isinstance(msg.content, str) else json.dumps(msg.content)
                    tools_used.append({"tool": t_name, "output": raw_content[:600]})

                    try:
                        parsed = json.loads(raw_content)
                        if isinstance(parsed, dict):
                            if "matches" in parsed:
                                for m in parsed["matches"]:
                                    if m.get("score", 0) >= 0.22:
                                        retrieved_chunks.append(m)
                                        if m.get("source"):
                                            sources.append(m["source"])
                            if "sources" in parsed and isinstance(parsed["sources"], list):
                                sources.extend(parsed["sources"])
                            if "policy_source" in parsed:
                                sources.append(parsed["policy_source"])
                    except Exception:
                        pass

            # Extract final assistant response text
            for msg in reversed(new_msgs):
                content = getattr(msg, "content", "")
                if isinstance(content, list):
                    text_parts = [
                        part.get("text", "") if isinstance(part, dict) else str(part)
                        for part in content
                    ]
                    content = "\n".join(p for p in text_parts if p).strip()
                if content and not isinstance(msg, ToolMessage):
                    final_answer = content
                    break

            if not retrieved_chunks:
                preview_hits = search_policy(clean_q, top_k=3)
                retrieved_chunks = [c for c in preview_hits if c["score"] >= 0.25]

            # Remove source attributions if the assistant explicitly couldn't find information
            if "could not find information" in final_answer.lower():
                sources = []
            else:
                sources = list(dict.fromkeys(sources))

            tool_names = list(dict.fromkeys(t["tool"] for t in tools_used))
            memory_store.add_exchange(
                session_id=session_id,
                user_text=clean_q,
                assistant_text=final_answer,
                sources=sources,
                tools_used=tool_names,
            )

            return {
                "success": True,
                "answer": final_answer,
                "sources": sources,
                "tools_used": tools_used,
                "retrieved_chunks": retrieved_chunks[:3],
                "history": memory_store.get_history(session_id),
            }

        except Exception as exc:
            return {
                "success": False,
                "error": (
                    "The AI assistant encountered a service issue while processing your request. "
                    f"Verify your API key/model settings in .env ({type(exc).__name__})."
                ),
                "answer": "",
                "sources": [],
                "tools_used": [],
                "retrieved_chunks": [],
                "history": memory_store.get_history(session_id),
            }


assistant_service = TravelPolicyAssistantService()