import os
from typing import Dict, Any, List
from dotenv import load_dotenv
from langchain_core.messages import SystemMessage, HumanMessage

from src.embeddings import search_policy

load_dotenv()


def get_llm(temperature: float = 0.0):
    """Initialize configured LLM provider from .env."""
    provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()

    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            temperature=temperature,
        )
    elif provider == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            temperature=temperature,
        )
    elif provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            temperature=temperature,
        )
    elif provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(
            model=os.getenv("OLLAMA_MODEL", "llama3.1"),
            temperature=temperature,
        )
    else:
        raise ValueError(f"Unsupported LLM_PROVIDER '{provider}'. Choose gemini, groq, openai, or ollama.")


def answer_with_rag(query: str, top_k: int = 3) -> Dict[str, Any]:
    """Standalone Day 2 RAG pipeline with hallucination prevention and source attribution."""
    if not query or not query.strip():
        return {
            "answer": "Please enter a valid travel policy question.",
            "sources": [],
            "chunks": [],
        }

    retrieved = search_policy(query, top_k=top_k)
    # Low cosine similarity safeguard for unrelated topics
    relevant = [c for c in retrieved if c["score"] >= 0.22]

    if not relevant:
        return {
            "answer": "I could not find information about this topic in the available policy documents.",
            "sources": [],
            "chunks": retrieved,
        }

    context_blocks = [
        f"} | Relevance: {c['score']}]\n{c['content']}"
        for c in relevant
    ]
    context_str = "\n\n---\n\n".join(context_blocks)

    system_msg = SystemMessage(
        content=(
            "You are a corporate travel policy assistant. Answer ONLY using the provided policy context. "
            "If the answer is NOT explicitly covered in the context (for example, hotel bookings, flights, "
            "or rental cars), reply strictly: 'I could not find information about [topic] in the available "
            "policy documents.' Do not invent policies."
        )
    )
    user_msg = HumanMessage(
        content=f"Policy Context:\n{context_str}\n\nEmployee Question: {query}"
    )

    llm = get_llm(temperature=0.0)
    response = llm.invoke([system_msg, user_msg])
    answer_text = response.content if hasattr(response, "content") else str(response)

    unfound_phrase = "could not find information" in answer_text.lower()
    sources: List[str] = (
        [] if unfound_phrase else list(dict.fromkeys(c["source"] for c in relevant))
    )

    return {
        "answer": answer_text,
        "sources": sources,
        "chunks": relevant,
    }


if __name__ == "__main__":
    for q in [
        "What is the standard travel limit in India?",
        "Does the company reimburse hotel expenses?",
    ]:
        res = answer_with_rag(q)
        print(f"\nQ: {q}\nA: {res['answer']}\nSources: {res['sources']}")