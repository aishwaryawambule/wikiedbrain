from __future__ import annotations

import os
import re

from .ollama import OllamaError, chat
from .prompt_loader import build_query_messages
from .wikiio import list_md_files, read_text


def _score(question: str, text: str) -> int:
    q_terms = [t for t in re.split(r"[^a-zA-Z0-9]+", question.lower()) if len(t) >= 3]
    hay = text.lower()
    return sum(hay.count(t) for t in q_terms)


def _wants_chronology(question: str) -> bool:
    q = question.lower()
    if re.search(r"\b\d{4}-\d{2}-\d{2}\b", q):
        return True
    return any(k in q for k in ["when", "timeline", "history", "recent", "latest", "log", "changelog"])


def query_command(
    *,
    ollama_url: str,
    model: str,
    wiki_dir: str,
    question: str,
    max_pages: int,
) -> int:
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
    wiki_files = [p for p in list_md_files(wiki_dir, exclude_hidden=True) if os.path.basename(p).endswith(".md")]
    if not wiki_files:
        print("Not available in wiki.")
        return 0

    index_path = os.path.join(wiki_dir, "index.md")
    log_path = os.path.join(wiki_dir, "log.md")
    want_log = _wants_chronology(question) and os.path.exists(log_path)

    scored: list[tuple[int, str]] = []
    for p in wiki_files:
        scored.append((_score(question, read_text(p)), p))
    scored.sort(reverse=True)

    chosen: list[str] = []
    if os.path.exists(index_path):
        chosen.append(index_path)
    if want_log:
        chosen.append(log_path)

    for score, p in scored:
        if len(chosen) >= max_pages:
            break
        if p in chosen:
            continue
        if score <= 0:
            continue
        chosen.append(p)

    if not chosen:
        chosen = [scored[0][1]]

    bundle = []
    refs = []
    for p in chosen:
        name = os.path.basename(p)
        refs.append(name)
        bundle.append(f"FILE: {name}\n\n{read_text(p)}")

    messages = build_query_messages(
        repo_root=repo_root,
        question=question,
        wiki_bundle="\n\n---\n\n".join(bundle),
    )

    try:
        out = chat(base_url=ollama_url, model=model, messages=messages, temperature=0.2, timeout_s=180.0)
    except OllamaError as e:
        print(str(e))
        return 3

    # Ensure references exist even if model forgets.
    if "References" not in out:
        out = out.rstrip() + "\n\nReferences:\n- " + "\n- ".join(refs) + "\n"
    print(out.rstrip())
    return 0
