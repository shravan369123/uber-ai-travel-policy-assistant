import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.agent import assistant_service
from src.memory import memory_store

SCENARIOS = [
    # Category A - RAG
    ("Category A – RAG", "s1", "", "What is the standard travel limit in India?"),
    ("Category A – RAG", "s2", "", "What is the standard travel limit in the US?"),
    ("Category A – RAG", "s3", "", "Are airport trips allowed?"),
    ("Category A – RAG", "s4", "", "Are late-night trips allowed?"),
    ("Category A – RAG", "s5", "", "What information is required for an expense?"),
    # Category B - Employee Eligibility
    ("Category B – Eligibility", "s6", "", "Is EMP001 eligible?"),
    ("Category B – Eligibility", "s7", "", "Is EMP002 eligible?"),
    ("Category B – Eligibility", "s8", "", "Is EMP004 eligible?"),
    ("Category B – Eligibility", "s9", "", "Is EMP999 eligible?"),
    # Category C - Trip Validation
    ("Category C – Trip Validation", "s10", "EMP001", "Can EMP001 take a ₹1,500 airport trip?"),
    ("Category C – Trip Validation", "s11", "EMP001", "Can EMP001 take a ₹2,500 airport trip?"),
    ("Category C – Trip Validation", "s12", "EMP003", "Can EMP003 take a $50 airport trip?"),
    ("Category C – Trip Validation", "s13", "EMP003", "Can EMP003 take a $100 airport trip?"),
    # Category D - Conversational Memory (Shared session 'mem_session')
    ("Category D – Memory Turn 1", "mem_session", "EMP001", "Can I take an airport trip?"),
    ("Category D – Memory Turn 2", "mem_session", "EMP001", "What if it costs ₹2,500?"),
    # Hallucination Tests
    ("Hallucination Guardrail", "h1", "", "Does the company reimburse hotel bookings?"),
    ("Hallucination Guardrail", "h2", "", "What is the maximum flight ticket price?"),
    ("Hallucination Guardrail", "h3", "", "Can I book a rental car?"),
]


def run_all_tests():
    memory_store.clear("mem_session")
    lines = ["# Functional & Hallucination Test Results\n"]

    for idx, (cat, sess, emp, q) in enumerate(SCENARIOS, 1):
        print(f"[{idx}/{len(SCENARIOS)}] Testing: {q}")
        res = assistant_service.ask(question=q, employee_id=emp, session_id=sess)
        tools = [t["tool"] for t in res.get("tools_used", [])]
        sources = res.get("sources", [])
        ans = res.get("answer") or res.get("error", "")

        lines.append(f"### Test {idx} ({cat})\n- **Question:** `{q}`")
        lines.append(f"- **Tools Used:** `{tools}`")
        lines.append(f"- **Policy Sources:** `{sources}`")
        lines.append(f"- **Assistant Output:**\n\n> {ans.replace(chr(10), ' ')}\n")

    # Error-handling check (empty question)
    empty_res = assistant_service.ask(question="   ", employee_id="EMP001", session_id="err")
    assert empty_res["success"] is False, "Empty question should fail gracefully"

    out_path = BASE_DIR / "tests" / "test_cases.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nAll {len(SCENARIOS)} scenarios executed. Report saved to {out_path}")


if __name__ == "__main__":
    run_all_tests()