"""
bibliomind/app.py
-----------------
Streamlit UI for Bibliomind — semantic search & Q&A over your personal library.

Run:  streamlit run app.py
"""

import streamlit as st
from pathlib import Path

# ── Page config (must be first Streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="Bibliomind",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS — editorial dark theme ────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,700;1,400&family=DM+Mono:wght@300;400&family=DM+Sans:wght@300;400;500&display=swap');

/* ── Root palette ─────────────────────────────── */
:root {
    --ink:       #0d0d0d;
    --paper:     #f5f0e8;
    --cream:     #ede8db;
    --amber:     #c8893a;
    --amber-lt:  #e8a84a;
    --muted:     #7a7060;
    --rule:      #d4cec0;
    --chip-bg:   #e8e2d4;
}

/* ── Global resets ────────────────────────────── */
html, body, [class*="css"]  {
    font-family: 'DM Sans', sans-serif;
    background-color: var(--paper) !important;
    color: var(--ink) !important;
}

/* ── Hide Streamlit chrome ────────────────────── */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 2rem; padding-bottom: 4rem; }

/* ── Masthead ─────────────────────────────────── */
.bm-masthead {
    border-bottom: 2px solid var(--ink);
    padding-bottom: 1.2rem;
    margin-bottom: 2rem;
}
.bm-logo {
    font-family: 'Playfair Display', serif;
    font-size: 2.6rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: var(--ink);
    line-height: 1;
}
.bm-tagline {
    font-family: 'DM Mono', monospace;
    font-size: 0.72rem;
    font-weight: 300;
    color: var(--muted);
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-top: 0.3rem;
}

/* ── Search input ─────────────────────────────── */
.stTextInput > div > div > input {
    background: var(--cream) !important;
    border: 1.5px solid var(--ink) !important;
    border-radius: 0 !important;
    color: var(--ink) !important;
    font-family: 'Playfair Display', serif !important;
    font-size: 1.05rem !important;
    padding: 0.75rem 1rem !important;
    box-shadow: 3px 3px 0 var(--ink) !important;
}
.stTextInput > div > div > input:focus {
    box-shadow: 4px 4px 0 var(--amber) !important;
    border-color: var(--amber) !important;
    outline: none !important;
}
.stTextInput label { display: none; }

/* ── Buttons ──────────────────────────────────── */
.stButton > button {
    background: var(--ink) !important;
    color: var(--paper) !important;
    border: none !important;
    border-radius: 0 !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.75rem !important;
    font-weight: 400 !important;
    letter-spacing: 0.1em !important;
    text-transform: uppercase !important;
    padding: 0.6rem 1.4rem !important;
    transition: background 0.15s;
}
.stButton > button:hover {
    background: var(--amber) !important;
    color: var(--ink) !important;
}

/* ── Answer card ──────────────────────────────── */
.bm-answer {
    background: var(--cream);
    border-left: 4px solid var(--amber);
    padding: 1.6rem 1.8rem;
    margin: 1.4rem 0;
    font-family: 'DM Sans', sans-serif;
    font-size: 1rem;
    line-height: 1.75;
}
.bm-answer-label {
    font-family: 'DM Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: var(--amber);
    margin-bottom: 0.7rem;
}

/* ── Source chips ─────────────────────────────── */
.bm-chunk {
    background: var(--chip-bg);
    border: 1px solid var(--rule);
    padding: 0.9rem 1.1rem;
    margin-bottom: 0.7rem;
    font-size: 0.82rem;
    line-height: 1.6;
    position: relative;
}
.bm-chunk-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.45rem;
}
.bm-source-name {
    font-family: 'DM Mono', monospace;
    font-size: 0.68rem;
    font-weight: 400;
    color: var(--ink);
    letter-spacing: 0.04em;
}
.bm-score-bar-wrap {
    display: flex;
    align-items: center;
    gap: 6px;
}
.bm-score-bar {
    width: 60px;
    height: 4px;
    background: var(--rule);
    border-radius: 2px;
    overflow: hidden;
}
.bm-score-fill {
    height: 100%;
    background: var(--amber);
    border-radius: 2px;
}
.bm-score-val {
    font-family: 'DM Mono', monospace;
    font-size: 0.62rem;
    color: var(--muted);
}
.bm-chunk-text {
    color: #3a3530;
    font-size: 0.81rem;
    line-height: 1.65;
}

/* ── Sidebar ──────────────────────────────────── */
[data-testid="stSidebar"] {
    background: var(--cream) !important;
    border-right: 1.5px solid var(--rule) !important;
}
[data-testid="stSidebar"] * { color: var(--ink) !important; }

.bm-stat {
    font-family: 'DM Mono', monospace;
    font-size: 0.72rem;
    color: var(--muted);
    margin-bottom: 0.3rem;
}
.bm-stat strong {
    font-size: 1.3rem;
    color: var(--ink);
    font-family: 'Playfair Display', serif;
}

.bm-book-item {
    padding: 0.4rem 0;
    border-bottom: 1px solid var(--rule);
    font-size: 0.78rem;
    line-height: 1.3;
}
.bm-book-chunks {
    font-family: 'DM Mono', monospace;
    font-size: 0.62rem;
    color: var(--muted);
}

/* ── Dividers & labels ────────────────────────── */
.bm-section-label {
    font-family: 'DM Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: var(--muted);
    border-bottom: 1px solid var(--rule);
    padding-bottom: 0.4rem;
    margin: 1.5rem 0 1rem;
}

/* ── Mode toggle radio ────────────────────────── */
.stRadio > div { flex-direction: row !important; gap: 1rem; }
.stRadio label { font-size: 0.82rem !important; }

/* ── Select box ───────────────────────────────── */
.stSelectbox > div > div {
    background: var(--cream) !important;
    border: 1px solid var(--rule) !important;
    border-radius: 0 !important;
}

/* ── Spinner ──────────────────────────────────── */
.stSpinner > div { border-color: var(--amber) transparent transparent transparent !important; }

hr { border-color: var(--rule) !important; }
</style>
""", unsafe_allow_html=True)


# ── Load retriever (cached) ───────────────────────────────────────────────────

@st.cache_resource(show_spinner=False)
def load_engine():
    from retriever import Bibliomind
    try:
        return Bibliomind(), None
    except Exception as e:
        return None, str(e)


# ── UI ────────────────────────────────────────────────────────────────────────

def score_bar_html(score: float) -> str:
    pct = int(score * 100)
    return f"""
    <div class="bm-score-bar-wrap">
        <div class="bm-score-bar">
            <div class="bm-score-fill" style="width:{pct}%"></div>
        </div>
        <span class="bm-score-val">{score:.2f}</span>
    </div>"""


def render_chunks(chunks):
    for c in chunks:
        loc_str = f" · {c.location}" if c.location else ""
        st.markdown(f"""
        <div class="bm-chunk">
            <div class="bm-chunk-header">
                <span class="bm-source-name">📄 {c.title}{loc_str}</span>
                {score_bar_html(c.score)}
            </div>
            <div class="bm-chunk-text">{c.text[:420]}{"…" if len(c.text) > 420 else ""}</div>
        </div>
        """, unsafe_allow_html=True)


def main():
    # ── Masthead ──
    st.markdown("""
    <div class="bm-masthead">
        <div class="bm-logo">Bibliomind</div>
        <div class="bm-tagline">Semantic search &amp; Q&amp;A · Personal Library Engine</div>
    </div>
    """, unsafe_allow_html=True)

    # ── Load engine ──
    engine, error = load_engine()

    if error:
        st.error(f"**Could not load the library index.**\n\n`{error}`")
        st.info("Run `python ingest.py` first to index your books.")
        st.stop()

    # ── Sidebar ──
    with st.sidebar:
        st.markdown("### 📚 Your Library")

        books  = engine.list_books()
        total  = engine.total_chunks()

        st.markdown(f"""
        <div class="bm-stat"><strong>{len(books)}</strong><br>books indexed</div>
        <div class="bm-stat"><strong>{total:,}</strong><br>embedded chunks</div>
        """, unsafe_allow_html=True)

        st.markdown("<div class='bm-section-label'>Books</div>", unsafe_allow_html=True)

        if books:
            for b in books:
                st.markdown(f"""
                <div class="bm-book-item">
                    {b['title']}<br>
                    <span class="bm-book-chunks">{b['chunks']} chunks</span>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.caption("No books indexed yet.")

        st.markdown("---")
        st.markdown("<div class='bm-section-label'>Options</div>", unsafe_allow_html=True)

        top_k = st.slider("Chunks to retrieve", min_value=3, max_value=12, value=6)

        book_options = ["All books"] + [b["source"] for b in books]
        book_filter_label = st.selectbox("Search within", book_options)
        book_filter = None if book_filter_label == "All books" else book_filter_label

    # ── Main area ──
    mode = st.radio(
        "Mode",
        ["Q&A  — get a sourced answer", "Search  — browse raw chunks"],
        horizontal=True,
        label_visibility="collapsed",
    )
    is_qa = mode.startswith("Q&A")

    placeholder = (
        "What does Cal Newport say about depth vs. shallow work?"
        if is_qa else
        "attention residue, flow state, deliberate practice"
    )

    query = st.text_input(
        "query",
        placeholder=placeholder,
        label_visibility="collapsed",
    )

    if not query:
        st.markdown("""
        <div style="margin-top: 3rem; color: #9a9080; font-family: 'Playfair Display', serif;
                    font-style: italic; font-size: 1.05rem; line-height: 1.8;">
            Ask a question and Bibliomind will retrieve the most relevant passages<br>
            from your library and synthesise a source-attributed answer.
        </div>
        """, unsafe_allow_html=True)
        return

    # ── Q&A mode ──
    if is_qa:
        with st.spinner("Searching library…"):
            answer = engine.ask(query, k=top_k, source_filter=book_filter)

        col_ans, col_src = st.columns([1.55, 1], gap="large")

        with col_ans:
            st.markdown("<div class='bm-section-label'>Answer</div>", unsafe_allow_html=True)
            st.markdown(f"""
            <div class="bm-answer">
                <div class="bm-answer-label">Bibliomind · {len(answer.chunks)} sources consulted</div>
                {answer.text.replace(chr(10), '<br>')}
            </div>
            """, unsafe_allow_html=True)

        with col_src:
            st.markdown("<div class='bm-section-label'>Source Chunks</div>", unsafe_allow_html=True)
            render_chunks(answer.chunks)

    # ── Search mode ──
    else:
        with st.spinner("Searching…"):
            chunks = engine.search(query, k=top_k, source_filter=book_filter)

        st.markdown(f"<div class='bm-section-label'>{len(chunks)} results</div>", unsafe_allow_html=True)

        for c in chunks:
            loc_str = f" · {c.location}" if c.location else ""
            with st.expander(f"📄 {c.title}{loc_str}  —  score {c.score:.3f}", expanded=True):
                st.write(c.text)


if __name__ == "__main__":
    main()
