"""
bibliomind/retriever.py
-----------------------
Handles semantic search against ChromaDB and Gemini-powered Q&A.
Imported by both app.py (Streamlit UI) and cli.py (terminal use).

Free tier: https://aistudio.google.com/app/apikey
Model: gemini-1.5-flash (15 RPM, 1M TPM free)
"""

import os
from dataclasses import dataclass
from typing import Optional

import chromadb
from chromadb.utils import embedding_functions
import google.generativeai as genai

# ── Config ────────────────────────────────────────────────────────────────────
CHROMA_DIR  = "./chroma_db"
COLLECTION  = "bibliomind"
EMBED_MODEL = "all-MiniLM-L6-v2"
GEMINI_MODEL = "gemini-1.5-flash"   # free tier; swap to "gemini-1.5-pro" for higher quality
DEFAULT_K   = 6   # number of chunks to retrieve

SYSTEM_PROMPT = """You are Bibliomind, an intelligent reading assistant with access to a curated personal library.

Your job is to answer questions using ONLY the passages provided. Rules:
1. Cite every factual claim using the source filename in brackets, e.g. [deep_work.pdf, p.42].
2. If multiple sources agree, cite all of them.
3. If the passages don't contain enough to answer fully, say so honestly — do not hallucinate.
4. Write in clear, flowing prose. No bullet dumps unless structure genuinely helps.
5. When quoting directly, use quotation marks and always cite page/chapter.

You are precise, intellectually honest, and a pleasure to read."""


# ── Data types ────────────────────────────────────────────────────────────────

@dataclass
class Chunk:
    text: str
    source: str      # filename
    title: str       # human-readable title
    score: float     # cosine relevance 0–1 (higher = more relevant)
    location: str    # "p.12" or "ch.3"

@dataclass
class Answer:
    text: str
    chunks: list[Chunk]
    query: str


# ── Retriever ─────────────────────────────────────────────────────────────────

class Bibliomind:
    def __init__(self):
        client = chromadb.PersistentClient(path=CHROMA_DIR)
        ef     = embedding_functions.SentenceTransformerEmbeddingFunction(
                     model_name=EMBED_MODEL
                 )
        self.collection = client.get_collection(
            name=COLLECTION,
            embedding_function=ef,
        )
        # Reads GEMINI_API_KEY from environment
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "GEMINI_API_KEY not set.\n"
                "Get a free key at https://aistudio.google.com/app/apikey\n"
                "Then run:  export GEMINI_API_KEY=your-key-here"
            )
        genai.configure(api_key=api_key)
        self.gemini = genai.GenerativeModel(
            model_name=GEMINI_MODEL,
            system_instruction=SYSTEM_PROMPT,
        )

    def search(self, query: str, k: int = DEFAULT_K, source_filter: Optional[str] = None) -> list[Chunk]:
        """
        Semantic search. Returns chunks sorted by relevance (descending).
        Optionally filter to a single book via source_filter (filename).
        """
        where = {"source": source_filter} if source_filter else None

        results = self.collection.query(
            query_texts=[query],
            n_results=k,
            include=["documents", "metadatas", "distances"],
            where=where,
        )

        chunks = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            # ChromaDB cosine distance: 0 = identical, 2 = opposite
            # Convert to similarity score 0–1
            score = round(max(0.0, 1.0 - dist), 3)

            # Build location string
            if "page" in meta:
                location = f"p.{meta['page']}"
            elif "chapter" in meta:
                location = f"ch.{meta['chapter']}"
            else:
                location = ""

            chunks.append(Chunk(
                text=doc,
                source=meta.get("source", "unknown"),
                title=meta.get("title", meta.get("source", "unknown")),
                score=score,
                location=location,
            ))

        return sorted(chunks, key=lambda c: c.score, reverse=True)

    def ask(self, query: str, k: int = DEFAULT_K, source_filter: Optional[str] = None) -> Answer:
        """
        Full RAG pipeline: retrieve → build prompt → call Claude → return Answer.
        """
        chunks = self.search(query, k=k, source_filter=source_filter)

        if not chunks:
            return Answer(
                text="No relevant passages found in the library for this question.",
                chunks=[],
                query=query,
            )

        # Build context block
        context_parts = []
        for c in chunks:
            loc = f", {c.location}" if c.location else ""
            context_parts.append(
                f"[{c.source}{loc}] (relevance: {c.score})\n{c.text}"
            )
        context = "\n\n---\n\n".join(context_parts)

        user_msg = f"""Here are the relevant passages from my library:

{context}

---

Question: {query}"""

        response = self.gemini.generate_content(user_msg)

        return Answer(
            text=response.text,
            chunks=chunks,
            query=query,
        )

    def list_books(self) -> list[dict]:
        """Return list of all indexed books with chunk counts."""
        results = self.collection.get(include=["metadatas"])
        book_chunks: dict[str, dict] = {}
        for meta in results["metadatas"]:
            src = meta.get("source", "unknown")
            if src not in book_chunks:
                book_chunks[src] = {
                    "source": src,
                    "title": meta.get("title", src),
                    "chunks": 0,
                }
            book_chunks[src]["chunks"] += 1
        return sorted(book_chunks.values(), key=lambda b: b["title"])

    def total_chunks(self) -> int:
        return self.collection.count()