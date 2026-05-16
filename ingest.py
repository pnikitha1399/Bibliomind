"""
bibliomind/ingest.py
--------------------
Ingests all PDF and EPUB files from a folder into a local ChromaDB vector store.

Usage:
    python ingest.py                        # uses ./books by default
    python ingest.py --books /path/to/books # custom folder
    python ingest.py --reset                # wipe DB and re-ingest everything
"""

import os
import sys
import argparse
import hashlib
from pathlib import Path

# ── Third-party ──────────────────────────────────────────────────────────────
try:
    import chromadb
    from chromadb.utils import embedding_functions
    import pypdf
    import ebooklib
    from ebooklib import epub
    from bs4 import BeautifulSoup
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError as e:
    print(f"\n[ERROR] Missing dependency: {e}")
    print("Run:  pip install -r requirements.txt\n")
    sys.exit(1)

# ── Config ────────────────────────────────────────────────────────────────────
CHROMA_DIR   = "./chroma_db"
COLLECTION   = "bibliomind"
EMBED_MODEL  = "all-MiniLM-L6-v2"
CHUNK_SIZE   = 512    # tokens (chars used as proxy; good balance for MiniLM)
CHUNK_OVERLAP = 64
BATCH_SIZE   = 256    # ChromaDB upsert batch size

# ── Helpers ───────────────────────────────────────────────────────────────────

def file_hash(path: str) -> str:
    """SHA-256 of file contents — used to skip already-ingested books."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()[:16]


def extract_pdf(path: str) -> list[dict]:
    """Returns list of {text, page} dicts."""
    pages = []
    reader = pypdf.PdfReader(path)
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        text = text.strip()
        if text:
            pages.append({"text": text, "page": i + 1})
    return pages


def extract_epub(path: str) -> list[dict]:
    """Returns list of {text, chapter} dicts."""
    book = epub.read_epub(path)
    chapters = []
    chap_num = 0
    for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
        soup = BeautifulSoup(item.get_content(), "html.parser")
        text = soup.get_text(separator="\n").strip()
        if len(text) > 100:  # skip near-empty items (nav, cover, etc.)
            chap_num += 1
            chapters.append({"text": text, "chapter": chap_num})
    return chapters


def get_book_title(path: str) -> str:
    """Derive a clean display name from filename."""
    stem = Path(path).stem
    # Replace underscores/hyphens with spaces, title-case
    return stem.replace("_", " ").replace("-", " ").title()


# ── Core ingestion ────────────────────────────────────────────────────────────

def ingest_book(filepath: str, collection, splitter, existing_sources: set):
    name     = os.path.basename(filepath)
    title    = get_book_title(filepath)
    ext      = Path(filepath).suffix.lower()
    fhash    = file_hash(filepath)
    hash_key = f"{name}::{fhash}"

    if hash_key in existing_sources:
        print(f"  ⏭  Skipping (already indexed): {name}")
        return 0

    print(f"  📖 Ingesting: {title}  [{ext[1:].upper()}]")

    if ext == ".pdf":
        pages = extract_pdf(filepath)
        unit_key = "page"
    elif ext == ".epub":
        pages = extract_epub(filepath)
        unit_key = "chapter"
    else:
        print(f"     ⚠ Unsupported format: {ext}")
        return 0

    if not pages:
        print(f"     ⚠ No extractable text found — skipping.")
        return 0

    ids, docs, metas = [], [], []

    for unit in pages:
        raw_text  = unit["text"]
        unit_num  = unit.get(unit_key, 0)
        chunks    = splitter.split_text(raw_text)

        for chunk_idx, chunk in enumerate(chunks):
            chunk = chunk.strip()
            if len(chunk) < 40:
                continue
            uid = f"{name}::{fhash}::{unit_num}::{chunk_idx}"
            ids.append(uid)
            docs.append(chunk)
            metas.append({
                "source":     name,
                "title":      title,
                "hash_key":   hash_key,
                unit_key:     unit_num,
                "chunk_index": chunk_idx,
            })

    # Upsert in batches
    for start in range(0, len(ids), BATCH_SIZE):
        collection.upsert(
            ids=ids[start:start + BATCH_SIZE],
            documents=docs[start:start + BATCH_SIZE],
            metadatas=metas[start:start + BATCH_SIZE],
        )

    print(f"     ✓ {len(ids)} chunks stored")
    return len(ids)


def get_existing_hash_keys(collection) -> set:
    """Fetch all hash_key metadata values to detect already-ingested books."""
    try:
        results = collection.get(include=["metadatas"])
        return {m["hash_key"] for m in results["metadatas"] if "hash_key" in m}
    except Exception:
        return set()


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Bibliomind — ingest books into ChromaDB")
    parser.add_argument("--books", default="./books", help="Folder containing PDF/EPUB files")
    parser.add_argument("--reset", action="store_true", help="Delete existing DB and re-ingest")
    args = parser.parse_args()

    books_dir = Path(args.books)
    if not books_dir.exists():
        print(f"[ERROR] Books folder not found: {books_dir}")
        sys.exit(1)

    # ── ChromaDB ──
    if args.reset and Path(CHROMA_DIR).exists():
        import shutil
        shutil.rmtree(CHROMA_DIR)
        print("🗑  Cleared existing database.\n")

    client = chromadb.PersistentClient(path=CHROMA_DIR)
    ef     = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name=EMBED_MODEL
             )
    collection = client.get_or_create_collection(
        name=COLLECTION,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )

    existing = get_existing_hash_keys(collection)
    files    = sorted(
        f for f in books_dir.iterdir()
        if f.suffix.lower() in {".pdf", ".epub"}
    )

    if not files:
        print(f"No PDF or EPUB files found in: {books_dir}")
        sys.exit(0)

    print(f"\n📚 Bibliomind Ingestion")
    print(f"   Books folder : {books_dir.resolve()}")
    print(f"   Vector store : {Path(CHROMA_DIR).resolve()}")
    print(f"   Found {len(files)} file(s)\n")

    total_chunks = 0
    for f in files:
        total_chunks += ingest_book(str(f), collection, splitter, existing)

    count = collection.count()
    print(f"\n✅ Done. Total chunks in DB: {count:,}  (+{total_chunks:,} this run)")


if __name__ == "__main__":
    main()
