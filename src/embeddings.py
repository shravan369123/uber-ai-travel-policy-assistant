import json
from pathlib import Path
from typing import List, Dict, Any
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

from src.ingestion import load_policy_documents, chunk_policy_documents, BASE_DIR

VECTOR_DIR = BASE_DIR / "vectorstore"
INDEX_PATH = VECTOR_DIR / "policy_faiss.index"
META_PATH = VECTOR_DIR / "policy_chunks.json"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"


class PolicyVectorStore:
    def __init__(self, model_name: str = EMBEDDING_MODEL_NAME):
        self.model_name = model_name
        self._encoder = None
        self.index = None
        self.chunks: List[Dict[str, Any]] = []

    @property
    def encoder(self) -> SentenceTransformer:
        if self._encoder is None:
            self._encoder = SentenceTransformer(self.model_name)
        return self._encoder

    def build_or_load(self, force_rebuild: bool = False) -> None:
        VECTOR_DIR.mkdir(parents=True, exist_ok=True)
        if not force_rebuild and INDEX_PATH.exists() and META_PATH.exists():
            self.index = faiss.read_index(str(INDEX_PATH))
            self.chunks = json.loads(META_PATH.read_text(encoding="utf-8"))
            if self.chunks and self.index.ntotal == len(self.chunks):
                return

        docs = load_policy_documents()
        self.chunks = chunk_policy_documents(docs, chunk_size=500, chunk_overlap=80)
        if not self.chunks:
            self.index = None
            return

        texts = [c["content"] for c in self.chunks]
        embeddings = self.encoder.encode(
            texts, convert_to_numpy=True, normalize_embeddings=True
        ).astype("float32")

        dim = embeddings.shape[1]
        # Inner product on L2-normalized vectors equals Cosine Similarity
        self.index = faiss.IndexFlatIP(dim)
        self.index.add(embeddings)

        faiss.write_index(self.index, str(INDEX_PATH))
        META_PATH.write_text(json.dumps(self.chunks, indent=2), encoding="utf-8")

    def search(
        self, query: str, top_k: int = 3, category_filter: str = ""
    ) -> List[Dict[str, Any]]:
        if self.index is None or not self.chunks:
            self.build_or_load()
        if self.index is None or not self.chunks or not query.strip():
            return []

        q_vec = self.encoder.encode(
            [query.strip()], convert_to_numpy=True, normalize_embeddings=True
        ).astype("float32")

        search_k = min(len(self.chunks), max(top_k * 3, top_k))
        scores, indices = self.index.search(q_vec, search_k)

        results: List[Dict[str, Any]] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.chunks):
                continue
            chunk = self.chunks[idx]
            meta = chunk["metadata"]
            if category_filter and category_filter.lower() not in (
                meta.get("policy_type", "").lower(),
                meta.get("country", "").lower(),
            ):
                continue

            results.append(
                {
                    "content": chunk["content"],
                    "metadata": meta,
                    "source": meta.get("source", "unknown"),
                    "score": round(float(score), 4),
                }
            )
            if len(results) >= top_k:
                break

        return results


_STORE_SINGLETON = PolicyVectorStore()


def get_vector_store() -> PolicyVectorStore:
    _STORE_SINGLETON.build_or_load()
    return _STORE_SINGLETON


def search_policy(query: str, top_k: int = 3) -> List[Dict[str, Any]]:
    """Day 2 semantic search entry point."""
    return get_vector_store().search(query=query, top_k=top_k)


if __name__ == "__main__":
    store = PolicyVectorStore()
    store.build_or_load(force_rebuild=True)
    hits = search_policy("Can I use Uber for an airport trip late at night?", top_k=3)
    for i, h in enumerate(hits, 1):
        print(f"{i}. {h['source']} (Cosine Score: {h['score']}) -> {h['content'][:110]}...")