from __future__ import annotations

import argparse

from .ingest import ingest_command
from .lint import lint_command
from .models import models_command
from .query import query_command
from .update import update_command


def run(args: argparse.Namespace) -> int:
    if args.cmd == "ingest":
        return ingest_command(
            ollama_url=args.ollama_url,
            model=args.model,
            raw_dir=args.raw_dir,
            wiki_dir=args.wiki_dir,
            paths=args.paths,
            dry_run=args.dry_run
        )
    if args.cmd == "query":
        return query_command(
            ollama_url=args.ollama_url,
            model=args.model,
            wiki_dir=args.wiki_dir,
            question=args.question,
            max_pages=args.max_pages,
        )
    if args.cmd == "update":
        return update_command(
            ollama_url=args.ollama_url,
            model=args.model,
            raw_dir=args.raw_dir,
            wiki_dir=args.wiki_dir,
            paths=args.paths,
            dry_run=args.dry_run,
            max_pages=args.max_pages
        )
    if args.cmd == "lint":
        return lint_command(wiki_dir=args.wiki_dir, fix=args.fix)
    if args.cmd == "models":
        return models_command(ollama_url=args.ollama_url)
    raise SystemExit(f"Unknown command: {args.cmd}")
