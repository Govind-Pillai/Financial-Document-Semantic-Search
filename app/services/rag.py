"""
RAG Service: ChromaDB + sentence-transformers embeddings + cross-encoder reranking.

Pipeline:
  Document text -> semantic chunking -> embeddings -> ChromaDB
  Query -> embedding -> vector search (top 20) -> cross-encoder rerank -> top 5
"""
import re
from typing import Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer, CrossEncoder
from app.config import settings

# Lazy-loaded singletons
_chroma_client: Optional[chromadb.PersistentClient] = None
_collection = None
_embedder: Optional[SentenceTransformer] = None
_reranker: Optional[CrossEncoder] = None


def _get_client():
    global _chroma_client, _collection
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(
            path=settings.CHROMA_DIR,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        _collection = _chroma_client.get_or_create_collection(
            name="financial_docs",
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def _get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(settings.EMBED_MODEL)
    return _embedder


def _get_reranker() -> CrossEncoder:
    global _reranker
    if _reranker is None:
        _reranker = CrossEncoder(settings.RERANK_MODEL)
    return _reranker


# ── Chunking ──────────────────────────────────────────────────────────────────

def _semantic_chunk(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]:
    """Split text into overlapping chunks on sentence boundaries."""
    # Split on sentence endings
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    chunks, current, current_len = [], [], 0

    for sentence in sentences:
        words = sentence.split()
        if current_len + len(words) > chunk_size and current:
            chunks.append(" ".join(current))
            # Keep overlap words
            overlap_words = current[-overlap:] if len(current) > overlap else current
            current = overlap_words + words
            current_len = len(current)
        else:
            current.extend(words)
            current_len += len(words)

    if current:
        chunks.append(" ".join(current))

    return [c for c in chunks if c.strip()]


# ── Public API ────────────────────────────────────────────────────────────────

def index_document(document_id: str, text: str, metadata: dict) -> int:
    """Chunk text, embed, and store in ChromaDB. Returns number of chunks stored."""
    if not text or not text.strip():
        return 0

    collection = _get_client()
    embedder = _get_embedder()

    chunks = _semantic_chunk(text)
    if not chunks:
        return 0

    embeddings = embedder.encode(chunks, show_progress_bar=False).tolist()

    ids = [f"{document_id}_chunk_{i}" for i in range(len(chunks))]
    metadatas = [{**metadata, "document_id": document_id, "chunk_index": i} for i in range(len(chunks))]

    # Upsert so re-indexing is idempotent
    collection.upsert(ids=ids, embeddings=embeddings, documents=chunks, metadatas=metadatas)
    return len(chunks)


def remove_document(document_id: str) -> int:
    """Remove all chunks for a document. Returns number of chunks removed."""
    collection = _get_client()
    results = collection.get(where={"document_id": document_id})
    if not results["ids"]:
        return 0
    collection.delete(ids=results["ids"])
    return len(results["ids"])


def semantic_search(query: str, top_k: int = 5, filter_doc_id: Optional[str] = None) -> list[dict]:
    """
    Embed query -> retrieve top 20 from ChromaDB -> rerank -> return top_k.
    """
    collection = _get_client()
    embedder = _get_embedder()
    reranker = _get_reranker()

    query_embedding = embedder.encode([query], show_progress_bar=False).tolist()

    where = {"document_id": filter_doc_id} if filter_doc_id else None
    n_results = min(20, collection.count())
    if n_results == 0:
        return []

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=n_results,
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    docs = results["documents"][0]
    metas = results["metadatas"][0]
    distances = results["distances"][0]

    if not docs:
        return []

    # Rerank with cross-encoder
    pairs = [[query, doc] for doc in docs]
    scores = reranker.predict(pairs)

    ranked = sorted(
        zip(scores, docs, metas, distances),
        key=lambda x: x[0],
        reverse=True,
    )[:top_k]

    return [
        {
            "score": float(score),
            "chunk": doc,
            "document_id": meta.get("document_id"),
            "chunk_index": meta.get("chunk_index"),
            "title": meta.get("title"),
            "company_name": meta.get("company_name"),
            "document_type": meta.get("document_type"),
        }
        for score, doc, meta, _ in ranked
    ]


def get_document_context(document_id: str) -> list[dict]:
    """Return all chunks for a document in order."""
    collection = _get_client()
    results = collection.get(
        where={"document_id": document_id},
        include=["documents", "metadatas"],
    )
    if not results["ids"]:
        return []

    chunks = sorted(
        zip(results["documents"], results["metadatas"]),
        key=lambda x: x[1].get("chunk_index", 0),
    )
    return [{"chunk_index": m.get("chunk_index"), "text": d} for d, m in chunks]
