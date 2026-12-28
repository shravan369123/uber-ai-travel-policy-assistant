import os
import sys
import uuid
from pathlib import Path
from flask import Flask, render_template, request, jsonify, session
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
load_dotenv()

from src.agent import assistant_service
from src.memory import memory_store
from src.tools import lookup_employee_raw
from src.ingestion import load_policy_documents
from src.embeddings import get_vector_store

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "uber-travel-assistant-secret")


def _get_session_id() -> str:
    if "session_id" not in session:
        session["session_id"] = str(uuid.uuid4())
    return session["session_id"]


@app.route("/", methods=["GET"])
def index():
    _get_session_id()
    return render_template("index.html")


@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    employee_id = (data.get("employee_id") or "").strip()
    category_filter = (data.get("category_filter") or "").strip()

    if not question:
        return jsonify({"success": False, "error": "Please enter a travel or policy question."}), 400

    session_id = _get_session_id()
    response = assistant_service.ask(
        question=question,
        employee_id=employee_id,
        session_id=session_id,
        category_filter=category_filter,
    )
    status_code = 200 if response.get("success") else 500
    return jsonify(response), status_code


@app.route("/clear", methods=["POST"])
def clear_conversation():
    session_id = _get_session_id()
    memory_store.clear(session_id)
    return jsonify({"success": True, "message": "Conversation memory cleared."})


@app.route("/employee/<emp_id>", methods=["GET"])
def employee_profile(emp_id: str):
    profile = lookup_employee_raw(emp_id)
    return jsonify(profile), (200 if profile.get("found") else 404)


@app.route("/policies", methods=["GET"])
def list_policies():
    docs = load_policy_documents()
    return jsonify(
        {
            "count": len(docs),
            "policies": [
                {
                    "filename": d["filename"],
                    "metadata": d["metadata"],
                    "content": d["content"],
                }
                for d in docs
            ],
        }
    )


@app.route("/health", methods=["GET"])
def health():
    store = get_vector_store()
    chunk_count = len(store.chunks) if store.chunks else 0
    return jsonify(
        {
            "status": "healthy",
            "llm_provider": os.getenv("LLM_PROVIDER", "gemini"),
            "indexed_chunks": chunk_count,
            "mcp_tools_ready": True,
        }
    )


if __name__ == "__main__":
    # Pre-warm FAISS vector store on startup
    get_vector_store()
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)