# 📚 Bibliomind

> Semantic search & Q&A engine over your personal library.  
> Source-attributed answers with chunk-level relevance scores across 200K+ embedded tokens.

---

## Architecture

```
books/                  ← drop your PDFs and EPUBs here
  ├── deep_work.pdf
  ├── atomic_habits.epub
  └── ...

ingest.py               ← chunk → embed → store in ChromaDB (run once)
retriever.py            ← search + Claude Q&A (used by app and CLI)
app.py                  ← Streamlit web UI
cli.py                  ← terminal interface
chroma_db/              ← auto-created local vector store (persistent)
```

**Stack:**

| Layer | Tool |
|---|---|
| Ingestion | `pypdf`, `ebooklib` |
| Chunking | `langchain-text-splitters` (512 chars, 64 overlap) |
| Embeddings | `sentence-transformers` — `all-MiniLM-L6-v2` (free, local) |
| Vector store | ChromaDB (local, persistent) |
| Q&A LLM | Claude `claude-sonnet-4-20250514` via Anthropic API |
| UI | Streamlit |

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Add your API key

```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

Add to `~/.bashrc` or `~/.zshrc` to make it permanent.

### 3. Add your books

Drop any `.pdf` or `.epub` files into the `books/` folder:

```
books/
  deep_work.pdf
  atomic_habits.epub
  thinking_fast_and_slow.pdf
  ...
```

### 4. Ingest (one-time)

```bash
python ingest.py
```

This will:
- Extract text from every PDF and EPUB
- Chunk into 512-character segments with 64-char overlap
- Embed using `all-MiniLM-L6-v2` (runs locally, no API cost)
- Store everything in `./chroma_db/`

**Expected output:**
```
📚 Bibliomind Ingestion
   Books folder : /path/to/bibliomind/books
   Vector store : /path/to/bibliomind/chroma_db
   Found 12 file(s)

  📖 Ingesting: Deep Work  [PDF]
     ✓ 847 chunks stored
  📖 Ingesting: Atomic Habits  [EPUB]
     ✓ 612 chunks stored
  ...

✅ Done. Total chunks in DB: 9,214  (+9,214 this run)
```

Ingestion is **incremental** — adding new books later won't re-process existing ones.

### 5. Launch the UI

```bash
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

---

## Usage

### Web UI (Streamlit)

**Q&A mode:** Ask a natural language question. Bibliomind retrieves the most relevant chunks, sends them to Claude, and returns a sourced answer with inline citations.

**Search mode:** Browse raw chunks ranked by semantic similarity — useful for exploring what's in your library without LLM inference.

Use the sidebar to:
- See all indexed books and chunk counts
- Filter search/Q&A to a specific book
- Adjust how many chunks to retrieve (3–12)

### CLI

```bash
# Ask a question
python cli.py ask "What is the relationship between habits and identity?"

# Raw semantic search
python cli.py search "deliberate practice flow state attention"

# List all indexed books
python cli.py books

# Retrieve more chunks for better coverage
python cli.py ask "How does sleep affect learning?" -k 10
```

---

## Adding books later

Just drop new files into `books/` and re-run:

```bash
python ingest.py
```

Already-indexed books are skipped (detected by file hash).

To rebuild from scratch:

```bash
python ingest.py --reset
```

---

## Configuration

Edit the top of `ingest.py` and `retriever.py` to tune:

| Setting | Default | Effect |
|---|---|---|
| `CHUNK_SIZE` | 512 | Larger = more context per chunk, fewer chunks |
| `CHUNK_OVERLAP` | 64 | Prevents information loss at boundaries |
| `EMBED_MODEL` | `all-MiniLM-L6-v2` | Swap to `all-mpnet-base-v2` for better quality |
| `DEFAULT_K` | 6 | Chunks retrieved per query |

---

## Scaling up

| Need | Solution |
|---|---|
| Better retrieval quality | Swap embeddings to `voyage-3` or `text-embedding-3-large` |
| Cross-encoder reranking | Add `cross-encoder/ms-marco-MiniLM-L-6-v2` post-retrieval |
| 500+ books | Switch ChromaDB to server mode, or migrate to pgvector |
| Persistent chat history | Add `st.session_state` conversation turns in `app.py` |
| Hybrid search | BM25 + vector (ChromaDB supports this natively) |

---

## Cost estimate

- **Ingestion**: $0 (embeddings run locally)
- **Q&A**: ~$0.003–0.01 per question (Claude Sonnet, ~1,500 tokens per query)
- **50 books, 200K chunks**: 0 storage cost (local ChromaDB)
