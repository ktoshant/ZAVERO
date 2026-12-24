import hashlib
import re
from collections import Counter

import chromadb

from .config import settings, project_path
from .ollama_client import embed_texts


client = chromadb.PersistentClient(path=str(project_path(settings.chroma_path)))
collection = client.get_or_create_collection(
    name="personal_knowledge",
    metadata={"hnsw:space": "cosine"},
)


def chunk_text(text: str, chunk_size: int = 1200, overlap: int = 200) -> list[str]:
    """Split extracted document text into overlapping chunks."""
    text = " ".join(text.split())
    if not text:
        return []

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(text):
            break
        start = max(end - overlap, start + 1)

    return chunks


def add_document(filename: str, text: str) -> dict:
    """Create embeddings and save document chunks in ChromaDB."""
    chunks = chunk_text(text)
    if not chunks:
        raise ValueError("No readable text was found in this document.")

    digest = hashlib.sha256((filename + text).encode("utf-8")).hexdigest()[:20]
    ids = [f"{digest}-{i}" for i in range(len(chunks))]

    # Embed in one batch rather than making one request per chunk.
    embeddings = embed_texts(chunks)

    collection.upsert(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=[
            {"filename": filename, "chunk": i}
            for i in range(len(chunks))
        ],
    )

    return {"filename": filename, "chunks_added": len(chunks)}


_STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "what", "who", "where",
    "when", "which", "how", "tell", "me", "about", "according", "to",
    "in", "on", "of", "for", "from", "please", "find", "search", "show",
    "give", "my", "and", "or", "does", "do", "this", "that", "document",
    "pdf", "file", "uploaded", "provided", "full",
}

_FIELD_SYNONYMS = {
    "name": {"candidate", "student", "applicant", "person"},
    "candidate": {"name", "student", "applicant"},
    "roll": {"number", "rollno", "rollnumber"},
    "number": {"roll", "rollno", "rollnumber"},
    "semester": {"sem"},
}


def _tokens(value: str) -> set[str]:
    return {
        token.lower()
        for token in re.findall(r"[A-Za-z0-9]+", value)
        if len(token) > 1 and token.lower() not in _STOP_WORDS
    }


def _lexical_score(query: str, document: str, filename: str) -> float:
    query_tokens = _tokens(query)
    if not query_tokens:
        return 0.0

    expanded = set(query_tokens)
    for token in query_tokens:
        expanded.update(_FIELD_SYNONYMS.get(token, set()))

    doc_tokens = _tokens(document)
    filename_tokens = _tokens(filename)

    content_hits = len(expanded.intersection(doc_tokens))
    filename_hits = len(query_tokens.intersection(filename_tokens))

    score = float(content_hits) + (2.0 * filename_hits)

    # Reward exact phrases and common field labels.
    normalized_query = " ".join(query.lower().split())
    normalized_doc = " ".join(document.lower().split())
    if len(normalized_query) > 4 and normalized_query in normalized_doc:
        score += 5.0

    if "name" in query_tokens and re.search(r"\b(name|candidate|student)\b", document, re.I):
        score += 2.0
    if "roll" in query_tokens and re.search(r"\broll\s*(no|number)?\b", document, re.I):
        score += 2.0

    return score


def search_knowledge(query: str, top_k: int | None = None) -> list[dict]:
    """
    Search exact words first (useful for names and IDs), then use vector
    similarity when keyword matching does not find a useful result.
    """
    count = collection.count()
    if count == 0:
        return []

    limit = max(1, top_k or settings.top_k)

    # A full local scan is inexpensive for a small personal document library
    # and avoids missing exact details because of vector ranking.
    all_items = collection.get(include=["documents", "metadatas"])
    documents = all_items.get("documents") or []
    metadatas = all_items.get("metadatas") or []
    ids = all_items.get("ids") or []

    lexical_matches = []
    for item_id, document, metadata in zip(ids, documents, metadatas):
        filename = metadata.get("filename", "Unknown")
        score = _lexical_score(query, document or "", filename)
        if score > 0:
            lexical_matches.append({
                "text": document or "",
                "filename": filename,
                "chunk": metadata.get("chunk", 0),
                "distance": None,
                "match_type": "keyword",
                "match_score": score,
                "id": item_id,
            })

    if lexical_matches:
        lexical_matches.sort(
            key=lambda item: (item["match_score"], -int(item["chunk"])),
            reverse=True,
        )
        return lexical_matches[:limit]

    # Semantic fallback for questions whose wording differs from the PDF.
    vector = embed_texts([query])[0]
    result = collection.query(
        query_embeddings=[vector],
        n_results=min(limit, count),
        include=["documents", "metadatas", "distances"],
    )

    matches = []
    docs = result.get("documents", [[]])[0]
    metas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]

    for document, metadata, distance in zip(docs, metas, distances):
        matches.append({
            "text": document or "",
            "filename": metadata.get("filename", "Unknown"),
            "chunk": metadata.get("chunk", 0),
            "distance": distance,
            "match_type": "semantic",
        })

    return matches


def list_documents() -> list[dict]:
    if collection.count() == 0:
        return []

    result = collection.get(include=["metadatas"])
    counts = {}

    for metadata in result.get("metadatas", []):
        name = metadata.get("filename", "Unknown")
        counts[name] = counts.get(name, 0) + 1

    return [
        {"filename": name, "chunks": count}
        for name, count in sorted(counts.items())
    ]


def delete_document(filename: str) -> int:
    result = collection.get(where={"filename": filename}, include=[])
    ids = result.get("ids", [])

    if ids:
        collection.delete(ids=ids)

    return len(ids)
