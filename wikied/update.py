from __future__ import annotations

import os
import re
from typing import Any

from .ollama import OllamaError, chat
from .prompt_loader import build_update_messages
from .jsonutil import try_parse_jsonish_object
from .wikiio import (
    append_log_entry,
    ensure_index_and_log,
    has_required_structure,
    list_md_files,
    missing_required_sections,
    normalize_to_schema,
    read_text,
    rebuild_index,
    today_iso,
    write_text,
)
from .linkfix import fix_wiki_links
from .frontmatter import ensure_source_raw



def _default_raw_paths(raw_dir: str) -> list[str]:
    paths = list_md_files(raw_dir, exclude_hidden=True)
    # Exclude raw/.obsidian if present (it's config, not a source).
    return [p for p in paths if os.path.sep + ".obsidian" + os.path.sep not in p]


def _score(haystack: str, text: str) -> int:
    terms = [t for t in re.split(r"[^a-zA-Z0-9]+", haystack.lower()) if len(t) >= 3]
    tl = text.lower()
    return sum(tl.count(t) for t in terms)


def update_command(
    *,
    ollama_url: str,
    model: str,
    raw_dir: str,
    wiki_dir: str,
    paths: list[str],
    dry_run: bool,
    max_pages: int = 10,
) -> int:
    """
    Reconcile new/changed raw knowledge with the existing wiki by asking the model
    to emit a JSON plan of wiki file writes.
    """
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
    raw_paths = paths or _default_raw_paths(raw_dir)
    if not raw_paths:
        print(f"No raw markdown files found under {raw_dir!r}.")
        return 2

    # Ensure the canonical nav/log pages exist. This also bootstraps an empty wiki.
    # For dry-run, we avoid writing anything, so we proceed with whatever already exists.
    if not dry_run:
        ensure_index_and_log(wiki_dir)

    wiki_files = []
    if os.path.isdir(wiki_dir):
        wiki_files = [p for p in list_md_files(wiki_dir, exclude_hidden=True) if os.path.basename(p).endswith(".md")]

    if not paths:
        changed_paths = []
        for rp in raw_paths:
            try:
                rmtime = os.path.getmtime(rp)
            except OSError:
                continue
            rrel = os.path.relpath(rp, repo_root).replace(os.path.sep, "/")
            matched = []
            for p in wiki_files:
                if os.path.basename(p) == "log.md": continue
                try:
                    txt = read_text(p)
                except Exception:
                    txt = ""
                if f"source_raw: {rrel}" in txt:
                    matched.append(p)
            if not matched:
                changed_paths.append(rp)
            else:
                for p in matched:
                    try:
                        if rmtime > os.path.getmtime(p):
                            changed_paths.append(rp)
                            break
                    except OSError:
                        pass
        if not changed_paths and raw_paths:
            print(f"No changed raw documents found (all {len(raw_paths)} up to date).")
            return 0
        raw_paths = changed_paths

    planned: list[tuple[str, str]] = []

    def _suggest_title_from_filename(filename: str) -> str:
        base = os.path.splitext(os.path.basename(filename))[0]
        base = base.replace("_", " ").replace("-", " ").strip()
        base = " ".join(base.split())
        return base.title() if base else "Untitled"

    for raw_path in raw_paths:
        raw_text = read_text(raw_path)
        raw_rel = os.path.relpath(os.path.abspath(raw_path), repo_root).replace(os.path.sep, "/")

        scored: list[tuple[int, str]] = []
        source_matched: list[str] = []
        for p in wiki_files:
            # Skip engine-maintained files from scoring/grounding.
            if os.path.basename(p) in {"index.md", "log.md"}:
                continue
            try:
                txt = read_text(p)
            except Exception:
                txt = ""
            if f"source_raw: {raw_rel}" in txt:
                source_matched.append(p)
            scored.append((_score(raw_text, txt), p))
        scored.sort(reverse=True)

        # Topic pages only; index/log are engine-maintained.
        chosen: list[str] = []

        chosen.extend([p for score, p in scored[:max_pages] if score > 0 and p not in chosen])
        # Strongly prefer pages already associated with this raw doc by moving them to the front.
        for p in reversed(source_matched):
            if p in chosen:
                chosen.remove(p)
            chosen.insert(0, p)
        # If there are no existing wiki pages besides index/log, that's fine; update can create pages.
        if not chosen and scored:
            chosen = [scored[0][1]]

        bundle = []
        for p in chosen:
            name = os.path.basename(p)
            bundle.append(f"FILE: {name}\n\n{read_text(p)}")

        messages = build_update_messages(
            repo_root=repo_root,
            raw_path=raw_path,
            raw_text=raw_text,
            wiki_bundle="\n\n---\n\n".join(bundle),
            today=today_iso(),
        )

        try:
            out = chat(base_url=ollama_url, model=model, messages=messages, temperature=0.1, timeout_s=180.0)
        except OllamaError as e:
            print(str(e))
            return 3

        obj = try_parse_jsonish_object(out)
        if obj is None:
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "Your previous response was not valid JSON.\n"
                        "Respond with ONLY the JSON object. Requirements:\n"
                        "- No trailing commas.\n"
                        "- Use double quotes for all JSON strings.\n"
                        "- Do not include any prose, markdown fences, or commentary.\n"
                        "- IMPORTANT: JSON strings must NOT contain literal newlines; use \\n inside strings.\n"
                    ),
                }
            )
            out = chat(base_url=ollama_url, model=model, messages=messages, temperature=0.1, timeout_s=180.0)
            obj = try_parse_jsonish_object(out)
            if obj is None:
                snippet = out[:800].replace("\n", "\\n")
                print(f"Invalid update output for {raw_path}: could not parse JSON. Model output starts: {snippet}")
                return 4

        # Accept either the update shape {"writes":[...]} or an ingest-like single-page shape
        # {"filename": "...", "markdown": "..."} (some models fall back to this).
        writes = obj.get("writes")
        if not isinstance(writes, list) or not writes:
            filename = str(obj.get("filename", "")).strip()
            markdown = obj.get("markdown")
            if filename and isinstance(markdown, str):
                writes = [{"filename": filename, "markdown": markdown}]
            else:
                # One more retry: explicitly require writes[].
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "Your last JSON did not include the required key writes[].\n"
                            "Respond with ONLY valid JSON in this exact shape:\n"
                            '{ "writes": [ { "filename": "some_page.md", "markdown": "# Title\\n\\n## Purpose\\n..." } ] }\n'
                            "No other keys, no prose."
                        ),
                    }
                )
                out = chat(base_url=ollama_url, model=model, messages=messages, temperature=0.1, timeout_s=180.0)
                obj2 = try_parse_jsonish_object(out)
                if obj2 is None:
                    snippet = out[:800].replace("\n", "\\n")
                    print(
                        f"Invalid update output for {raw_path}: could not parse JSON after writes[] retry. "
                        f"Model output starts: {snippet}"
                    )
                    return 4
                obj = obj2
                writes = obj.get("writes")
                if not isinstance(writes, list) or not writes:
                    print(f"Invalid update output for {raw_path}: missing writes[].")
                    return 4

        skipped_special: list[str] = []
        accepted_any = 0
        for w in writes:
            if not isinstance(w, dict):
                print(f"Invalid update output for {raw_path}: writes[] must contain objects.")
                return 4
            filename = str(w.get("filename", "")).strip()
            markdown = w.get("markdown")
            if not filename or not isinstance(markdown, str):
                print(f"Invalid update output for {raw_path}: writes[] missing filename/markdown.")
                return 4
            if filename in {"snake_case.md", "your_page_name.md", "some_page.md"}:
                print(f"Invalid update output for {raw_path}: placeholder filename {filename!r}.")
                return 4
            # Allow subfolders (e.g. "samples/foo.md") but prevent traversal/absolute paths.
            if filename.startswith(("/", "\\")) or "\\" in filename or ".." in filename.split("/"):
                print(f"Unsafe filename produced for {raw_path}: {filename!r}")
                return 4
            if not filename.lower().endswith(".md"):
                print(f"Invalid filename produced for {raw_path}: {filename!r} (must end with .md)")
                return 4
            if filename in {"index.md", "log.md"}:
                # Engine-maintained; ignore model attempts and rebuild/append after applying page updates.
                skipped_special.append(filename)
                continue

            wiki_path = os.path.join(wiki_dir, filename)
            if not has_required_structure(markdown):
                fixed = normalize_to_schema(markdown, suggested_title=_suggest_title_from_filename(filename))
                if not has_required_structure(fixed):
                    missing = ", ".join(missing_required_sections(markdown))
                    print(f"Updated wiki page does not match schema: {wiki_path} (missing: {missing})")
                    return 5
                markdown = fixed

            markdown = ensure_source_raw(markdown, source_raw=raw_rel)
            planned.append((wiki_path, markdown))
            if not dry_run:
                print(f"Updating: {filename}")
                write_text(wiki_path, markdown)
                if wiki_path not in wiki_files:
                    wiki_files.append(wiki_path)
            accepted_any += 1

        if skipped_special:
            uniq = ", ".join(sorted(set(skipped_special)))
            print(f"Note: ignoring model-proposed writes to engine-maintained files: {uniq}")

        if accepted_any == 0:
            # The most common failure is the model trying to rewrite index/log only.
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "You proposed no applicable writes (you may have tried to write index.md/log.md only).\n"
                        "Respond again with writes[] that updates/creates at least ONE real wiki page (not index.md/log.md).\n"
                        "Return ONLY valid JSON."
                    ),
                }
            )
            out = chat(base_url=ollama_url, model=model, messages=messages, temperature=0.1, timeout_s=180.0)
            obj = try_parse_jsonish_object(out)
            if obj is None:
                snippet = out[:800].replace("\n", "\\n")
                print(
                    f"Invalid update retry output for {raw_path}: could not parse JSON. "
                    f"Model output starts: {snippet}"
                )
                return 4
            writes2 = obj.get("writes")
            if not isinstance(writes2, list) or not writes2:
                print(f"Invalid update retry output for {raw_path}: missing writes[].")
                return 4
            for w in writes2:
                if not isinstance(w, dict):
                    continue
                filename = str(w.get("filename", "")).strip()
                markdown = w.get("markdown")
                if not filename or not isinstance(markdown, str):
                    continue
                if filename in {"index.md", "log.md"}:
                    continue
                if filename.startswith(("/", "\\")) or "\\" in filename or ".." in filename.split("/"):
                    continue
                if not filename.lower().endswith(".md"):
                    continue
                wiki_path = os.path.join(wiki_dir, filename)
                if not has_required_structure(markdown):
                    markdown = normalize_to_schema(markdown, suggested_title=_suggest_title_from_filename(filename))
                markdown = ensure_source_raw(markdown, source_raw=raw_rel)
                planned.append((wiki_path, markdown))
                if not dry_run:
                    print(f"Updating (retry): {filename}")
                    write_text(wiki_path, markdown)
                    if wiki_path not in wiki_files:
                        wiki_files.append(wiki_path)
                accepted_any += 1

    if dry_run:
        for path, _ in planned:
            print(f"Would write: {path}")
        return 0

    fix_wiki_links(wiki_dir)
    rebuild_index(wiki_dir)
    append_log_entry(wiki_dir, action="update", summary=f"Reconciled {len(raw_paths)} raw documents.")

    print(f"Updated wiki from {len(raw_paths)} raw documents (date={today_iso()}).")
    return 0
