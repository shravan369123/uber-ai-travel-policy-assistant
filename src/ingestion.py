import re
from pathlib import Path
from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter

BASE_DIR = Path(__file__).resolve().parent.parent
POLICY_DIR = BASE_DIR / "data" / "company_policy"

EXPECTED_FILES = [
    "travel_policy_india.txt",
    "travel_policy_us.txt",
    "airport_policy.txt",
    "employee_eligibility.txt",
    "expense_policy.txt",
    "cancellation_policy.txt",
    "approval_policy.txt",
]


def infer_metadata(filename: str) -> Dict[str, str]:
    """Infer policy_type and country metadata from policy filename."""
    lower = filename.lower()
    if "india" in lower:
        country = "India"
    elif "_us" in lower or "usa" in lower:
        country = "US"
    else:
        country = "Global"

    if "airport" in lower:
        policy_type = "airport"
    elif "eligibility" in lower:
        policy_type = "eligibility"
    elif "expense" in lower:
        policy_type = "expense"
    elif "cancellation" in lower:
        policy_type = "cancellation"
    elif "approval" in lower:
        policy_type = "approval"
    else:
        policy_type = "travel"

    return {
        "source": filename,
        "policy_type": policy_type,
        "country": country,
    }


def clean_policy_text(raw_text: str) -> str:
    """Clean extra whitespace and control chars while preserving headings and structure."""
    if not raw_text or not raw_text.strip():
        return ""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    # Remove non-printable control characters except newline/tab
    text = re.sub(r"[^\x09\x0A\x20-\x7E\u00A0-\uFFFF]", "", text)
    # Collapse horizontal spaces while keeping line breaks for headings
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    cleaned = "\n".join(lines)
    # Collapse 3+ consecutive blank lines into 2
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def load_policy_documents(policy_dir: Path = POLICY_DIR) -> List[Dict[str, Any]]:
    """Load and clean all .txt policy files with missing/empty safeguards."""
    documents: List[Dict[str, Any]] = []

    if not policy_dir.exists():
        print(f"[WARNING] Policy directory not found: {policy_dir}")
        return documents

    discovered = sorted([p.name for p in policy_dir.glob("*.txt")])
    all_targets = list(dict.fromkeys(EXPECTED_FILES + discovered))

    print(f"\n{'Document':<34} {'Characters':>12}")
    print("-" * 48)

    for fname in all_targets:
        fpath = policy_dir / fname
        if not fpath.exists():
            print(f"{fname:<34} {'[MISSING]':>12}")
            continue

        raw_content = fpath.read_text(encoding="utf-8", errors="ignore")
        cleaned_content = clean_policy_text(raw_content)

        if not cleaned_content:
            print(f"{fname:<34} {'0 [EMPTY]':>12}")
            continue

        print(f"{fname:<34} {len(cleaned_content):>12,}")
        documents.append(
            {
                "filename": fname,
                "content": cleaned_content,
                "metadata": infer_metadata(fname),
            }
        )

    print("-" * 48)
    return documents


def chunk_policy_documents(
    documents: List[Dict[str, Any]],
    chunk_size: int = 500,
    chunk_overlap: int = 80,
) -> List[Dict[str, Any]]:
    """
    Split cleaned documents into retrieval-ready chunks.
    Rationale:
      - chunk_size=500 captures full policy clauses + monetary thresholds together.
      - chunk_overlap=80 prevents cut-offs between headings and rule conditions.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: List[Dict[str, Any]] = []
    for doc in documents:
        split_texts = splitter.split_text(doc["content"])
        for idx, chunk_text in enumerate(split_texts):
            chunk_meta = {
                **doc["metadata"],
                "chunk_id": f"{doc['filename']}::chunk_{idx}",
                "chunk_index": idx,
            }
            chunks.append({"content": chunk_text, "metadata": chunk_meta})

    return chunks


if __name__ == "__main__":
    docs = load_policy_documents()
    chunks = chunk_policy_documents(docs)
    print(f"\nLoaded {len(docs)} valid documents -> Generated {len(chunks)} chunks.")
    if chunks:
        print("\nSample Chunk Metadata:", chunks[0]["metadata"])