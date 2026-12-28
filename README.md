# Uber for Business – AI Travel & Policy Assistant

## 1. Business Problem
Corporate employees frequently struggle to interpret multi-country ground travel rules, late-night ride policies, airport transfer allowances, and expense approval thresholds. Manual HR/finance ticket reviews create delays and inconsistent compliance decisions.

## 2. Solution
An end-to-end **AI Travel & Policy Assistant** combining **Retrieval-Augmented Generation (RAG)**, **LangGraph Agentic Tool Calling**, **Conversational Memory**, **Model Context Protocol (MCP)**, and an interactive **Flask Command Center UI** to answer grounded policy questions, verify employee eligibility, validate proposed trips, and compute reimbursable amounts with source attribution.

## 3. Architecture
```text
User
 ↓
Flask Web UI (HTML/CSS/JS + X-Ray Telemetry Drawer)
 ↓
Flask REST API (/ask, /clear, /employee/<id>, /policies, /health)
 ↓
TravelPolicyAssistantService (LangGraph ReAct Agent)
 ↓
RAG + Tools + Session Memory
 ↓
FAISS Vector Store (SentenceTransformers) + MCP Tool Server
 ↓
LLM (Gemini / Groq / OpenAI / Ollama)
 ↓
Grounded Response + Policy Sources + Tool Execution Trace
```

## 4. Technology Stack
- **Backend & Web:** Python, Flask, Gunicorn, HTML5, CSS3, Vanilla JavaScript
- **AI / Orchestration:** LangChain, LangGraph, Google Gemini / Groq / OpenAI / Ollama
- **Embeddings & Vector Store:** Sentence Transformers (`all-MiniLM-L6-v2`), FAISS (`IndexFlatIP` Cosine Similarity)
- **Protocols & Data:** Model Context Protocol (`FastMCP`), Pandas, NumPy
- **Version Control:** Git & GitHub

## 5. RAG Workflow
```text
Policy .txt Documents → Cleaning & Metadata Enrichment → Recursive Chunking (500 chars / 80 overlap)
→ SentenceTransformer Embeddings → Normalized FAISS Vector Index → Top-K Cosine Retrieval
→ Strict Grounded Prompt → Answer + Source Attribution
```

## 6. Agent Workflow
- **Policy Queries:** Invokes `search_company_policy` to retrieve top-K chunks from FAISS.
- **Eligibility Queries:** Invokes `check_employee_eligibility` against `data/employees.csv`.
- **Trip Validations:** Combines `check_employee_eligibility`, `search_company_policy`, `validate_trip`, and `calculate_reimbursement`.
- **Multi-Turn Follow-ups:** Resolves conversational references (e.g., *"What if it costs ₹2,500?"*) via `ConversationMemoryStore`.

## 7. Flask Application
- **Routes:** `GET /` (Dashboard UI), `POST /ask` (Agent query), `POST /clear` (Reset memory), `GET /employee/<emp_id>` (Live badge verification), `GET /policies` (Source viewer), `GET /health` (Engine status).
- **Separation of Concerns:** `app/app.py` handles HTTP validation and session IDs while delegating all AI orchestration to `src/agent.py`.

## 8. Testing
Covers 18 automated test cases across RAG, Employee Eligibility, Trip Validation, Multi-Turn Memory, Hallucination Prevention (hotels, flights, rental cars), and graceful error handling. See `tests/test_cases.md` for full outputs.

## 9. Prompt Improvements (4 Cs Framework)
1. **RAG Hallucination Guardrail:** Upgraded an unconstrained context prompt using Context, Clarity, Constraints, and Customization so out-of-scope topics (hotels/flights/rental cars) return explicit unavailability notices rather than fabricated policies.
2. **Multi-Tool + Pronoun Resolution:** Refined the agent system prompt so follow-up turns resolve implicit trip types from session history and validate employee eligibility prior to approving spend.

## 10. Limitations
- Covers fictional training policies for corporate ground rides; does not book live Uber rides or process real payment payouts.
- Session memory is stored in-process (resets on server restart unless backed by Redis/PostgreSQL).
- Policy limits reflect static `.txt` documents until re-indexed.