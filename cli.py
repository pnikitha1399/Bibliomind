"""
bibliomind/cli.py
-----------------
Terminal interface for Bibliomind — useful for quick lookups without launching Streamlit.

Usage:
    python cli.py ask "What is the relationship between habits and identity?"
    python cli.py search "deliberate practice flow state"
    python cli.py books
"""

import sys
import argparse
import textwrap

def fmt(text: str, width: int = 88) -> str:
    return "\n".join(textwrap.fill(line, width) for line in text.splitlines())

AMBER = "\033[33m"
BOLD  = "\033[1m"
DIM   = "\033[2m"
RESET = "\033[0m"
LINE  = "─" * 72


def cmd_ask(engine, args):
    query = " ".join(args.query)
    print(f"\n{BOLD}❓ {query}{RESET}")
    print(LINE)
    print(f"{DIM}Retrieving {args.k} chunks…{RESET}")

    answer = engine.ask(query, k=args.k)

    print(f"\n{AMBER}{BOLD}ANSWER{RESET}")
    print(LINE)
    print(fmt(answer.text))
    print()

    print(f"{DIM}SOURCES  ({len(answer.chunks)} chunks){RESET}")
    print(LINE)
    for i, c in enumerate(answer.chunks, 1):
        loc = f" {c.location}" if c.location else ""
        bar = "█" * int(c.score * 20) + "░" * (20 - int(c.score * 20))
        print(f"{BOLD}[{i}]{RESET} {c.title}{DIM}{loc}{RESET}  {AMBER}{bar}{RESET} {c.score:.3f}")
        snippet = c.text[:240].replace("\n", " ").strip()
        if len(c.text) > 240:
            snippet += "…"
        print(f"    {DIM}{snippet}{RESET}")
        print()


def cmd_search(engine, args):
    query = " ".join(args.query)
    print(f"\n{BOLD}🔍 {query}{RESET}")
    print(LINE)

    chunks = engine.search(query, k=args.k)

    for i, c in enumerate(chunks, 1):
        loc = f" {c.location}" if c.location else ""
        bar = "█" * int(c.score * 20) + "░" * (20 - int(c.score * 20))
        print(f"{BOLD}[{i}]{RESET} {c.title}{DIM}{loc}{RESET}")
        print(f"    {AMBER}{bar}{RESET} relevance {c.score:.3f}")
        print(fmt(c.text, 80))
        print()


def cmd_books(engine, _args):
    books = engine.list_books()
    total = engine.total_chunks()
    print(f"\n{BOLD}📚 Bibliomind Library  —  {total:,} total chunks{RESET}")
    print(LINE)
    for b in books:
        print(f"  {AMBER}•{RESET} {b['title']:<45} {DIM}{b['chunks']:>5} chunks{RESET}")
    print()


def main():
    parser = argparse.ArgumentParser(prog="bibliomind", description="Bibliomind CLI")
    sub = parser.add_subparsers(dest="cmd")

    p_ask = sub.add_parser("ask", help="Ask a question and get a sourced answer")
    p_ask.add_argument("query", nargs="+")
    p_ask.add_argument("-k", type=int, default=6, help="Number of chunks (default: 6)")

    p_search = sub.add_parser("search", help="Semantic chunk search (no LLM)")
    p_search.add_argument("query", nargs="+")
    p_search.add_argument("-k", type=int, default=6, help="Number of chunks (default: 6)")

    sub.add_parser("books", help="List all indexed books")

    args = parser.parse_args()
    if not args.cmd:
        parser.print_help()
        sys.exit(0)

    try:
        from retriever import Bibliomind
        engine = Bibliomind()
    except Exception as e:
        print(f"\n[ERROR] Could not load library: {e}")
        print("Run:  python ingest.py\n")
        sys.exit(1)

    {"ask": cmd_ask, "search": cmd_search, "books": cmd_books}[args.cmd](engine, args)


if __name__ == "__main__":
    main()
