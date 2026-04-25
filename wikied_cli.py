#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import sys

from wikied.app import run


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="wikiedbrain", description="Local-first llm-wiki engine backed by Ollama.")
    parser.add_argument(
        "--ollama-url",
        default=os.environ.get("OLLAMA_URL", "http://localhost:11434"),
        help="Ollama base URL (default: %(default)s, env: OLLAMA_URL)",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("OLLAMA_MODEL", "gemma4:latest"),
        help="Ollama model name (default: %(default)s, env: OLLAMA_MODEL)",
    )
    parser.add_argument(
        "--raw-dir",
        default="raw",
        help="Raw sources directory (default: %(default)s)",
    )
    parser.add_argument(
        "--wiki-dir",
        default="wiki",
        help="Generated wiki directory (default: %(default)s)",
    )

    sub = parser.add_subparsers(dest="cmd", required=True)

    ingest = sub.add_parser("ingest", help="Ingest raw markdown into wiki pages")
    ingest.add_argument(
        "paths",
        nargs="*",
        help="Raw file paths to ingest (default: ingest all *.md under raw-dir, excluding .obsidian)",
    )
    ingest.add_argument(
        "--dry-run",
        action="store_true",
        help="Do not write files; print planned writes",
    )

    query = sub.add_parser("query", help="Answer a question using ONLY the wiki content")
    query.add_argument("question", help="User question")
    query.add_argument("--max-pages", type=int, default=6, help="Max wiki pages to include (default: %(default)s)")

    update = sub.add_parser("update", help="Reconcile changed raw markdown with existing wiki pages")
    update.add_argument(
        "paths",
        nargs="*",
        help="Raw file paths to reconcile (default: update all *.md under raw-dir, excluding .obsidian)",
    )
    update.add_argument(
        "--dry-run",
        action="store_true",
        help="Do not write files; print planned writes",
    )
    update.add_argument("--max-pages", type=int, default=10, help="Max wiki pages to include (default: %(default)s)")

    lint = sub.add_parser("lint", help="Lightweight wiki lint checks (links/orphans/structure)")
    lint.add_argument("--fix", action="store_true", help="Apply safe auto-fixes where possible")

    sub.add_parser("models", help="List available local Ollama models")

    args = parser.parse_args(argv)
    return run(args)


def main_entry() -> None:
    raise SystemExit(main(sys.argv[1:]))


if __name__ == "__main__":
    main_entry()
