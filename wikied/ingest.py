from __future__ import annotations

import os
import re
from typing import Any

from .ollama import OllamaError, chat
from .prompt_loader import build_ingest_messages
from .jsonutil import strip_code_fences, try_parse_jsonish_object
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


def _parse_fallback_block(s: str) -> dict[str, Any] | None:
    """
    Fallback for models that can't produce valid JSON (often due to unescaped newlines
    inside JSON strings). Expected format:

    FILENAME: some_page.md
    TITLE: Page Title
    MARKDOWN:
    <full markdown...>
    """
    s = s.strip()
    m_fn = re.search(r"(?mi)^\s*FILENAME:\s*(.+?)\s*$", s)
    m_title = re.search(r"(?mi)^\s*TITLE:\s*(.+?)\s*$", s)
    m_md = re.search(r"(?mis)^\s*MARKDOWN:\s*\n(.*)$", s)
    if not (m_fn and m_title and m_md):
        return None
    return {"filename": m_fn.group(1).strip(), "title": m_title.group(1).strip(), "markdown": m_md.group(1).rstrip()}


def _default_raw_paths(raw_dir: str) -> list[str]:
    paths = list_md_files(raw_dir, exclude_hidden=True)
    # Exclude raw/.obsidian if present (it's config, not a source).
    return [p for p in paths if os.path.sep + ".obsidian" + os.path.sep not in p]


def ingest_command(
    *,
    ollama_url: str,
    model: str,
    raw_dir: str,
    wiki_dir: str,
    paths: list[str],
    dry_run: bool,
) -> int:
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
    raw_paths = paths or _default_raw_paths(raw_dir)
    if not raw_paths:
        print(f"No raw markdown files found under {raw_dir!r}.")
        return 2

    # Ensure these exist early so the wiki always has the canonical navigation/log files.
    if not dry_run:
        ensure_index_and_log(wiki_dir)

    planned: list[tuple[str, str]] = []

    def _maybe_unescape_markdown(md: str) -> str:
        # If we had to use a loose parser, we may have captured literal backslash escapes.
        # Only unescape when the document appears to have lots of "\\n" and few real newlines.
        if "\\n" in md and md.count("\n") < 5:
            md = md.replace("\\r\\n", "\n").replace("\\n", "\n")
        if "\\t" in md and "\t" not in md:
            md = md.replace("\\t", "\t")
        if '\\"' in md:
            md = md.replace('\\"', '"')
        # Keep as the last step.
        if "\\\\" in md and "\\n" not in md:
            md = md.replace("\\\\", "\\")
        return md

    def _suggest_title_from_filename(filename: str) -> str:
        base = os.path.splitext(os.path.basename(filename))[0]
        base = base.replace("_", " ").replace("-", " ").strip()
        base = " ".join(base.split())
        if not base:
            return "Untitled"
        # Simple title-case; keep as a fallback only.
        return base.title()

    def _is_safe_wiki_relpath(filename: str) -> bool:
        if not filename or filename in {"snake_case.md", "your_page_name.md", "some_page.md"}:
            return False
        if filename.startswith(("/", "\\")):
            return False
        if "\\" in filename:
            return False
        if ".." in filename.split("/"):
            return False
        if not filename.lower().endswith(".md"):
            return False
        return True

    for raw_path in raw_paths:
        raw_text = read_text(raw_path)
        messages = build_ingest_messages(repo_root=repo_root, raw_path=raw_path, raw_text=raw_text)

        try:
            out = chat(base_url=ollama_url, model=model, messages=messages, temperature=0.1, timeout_s=180.0)
        except OllamaError as e:
            print(str(e))
            return 3

        obj = try_parse_jsonish_object(out)
        if obj is None:
            # One retry with stricter instruction.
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
                # Final fallback: ask for a parseable non-JSON block format.
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "You are failing to produce valid JSON.\n"
                            "Respond in this exact plain-text format (no code fences):\n"
                            "FILENAME: some_page.md\n"
                            "TITLE: Page Title\n"
                            "MARKDOWN:\n"
                            "# Title\n"
                            "... (full page markdown)\n"
                        ),
                    }
                )
                out = chat(base_url=ollama_url, model=model, messages=messages, temperature=0.1, timeout_s=180.0)
                out2 = strip_code_fences(out)
                fb = _parse_fallback_block(out2)
                if fb is None:
                    snippet = out[:800].replace("\n", "\\n")
                    print(
                        f"Invalid ingest output for {raw_path}: could not parse JSON or fallback block. "
                        f"Model output starts: {snippet}"
                    )
                    return 4
                obj = fb

        writes = obj.get("writes")
        if not isinstance(writes, list) or not writes:
            # Back-compat: accept a single-page shape.
            filename = str(obj.get("filename", "")).strip()
            markdown = obj.get("markdown")
            if filename and isinstance(markdown, str):
                writes = [{"filename": filename, "markdown": markdown}]
            else:
                print(f"Invalid ingest output for {raw_path}: missing writes[].")
                return 4

        accepted_any = 0
        raw_rel = os.path.relpath(raw_path, repo_root).replace(os.path.sep, "/")
        for w in writes:
            if not isinstance(w, dict):
                print(f"Invalid ingest output for {raw_path}: writes[] must contain objects.")
                return 4
            filename = str(w.get("filename", "")).strip()
            markdown = w.get("markdown")
            if not filename or not isinstance(markdown, str):
                print(f"Invalid ingest output for {raw_path}: writes[] missing filename/markdown.")
                return 4
            if filename in {"index.md", "log.md"}:
                # Engine-maintained.
                continue
            if not _is_safe_wiki_relpath(filename):
                print(f"Unsafe/invalid filename produced for {raw_path}: {filename!r}")
                return 4

            markdown = _maybe_unescape_markdown(markdown)
            markdown = ensure_source_raw(markdown, source_raw=raw_rel)
            wiki_path = os.path.join(wiki_dir, filename)

            if not has_required_structure(markdown):
                fixed = normalize_to_schema(markdown, suggested_title=_suggest_title_from_filename(filename))
                if not has_required_structure(fixed):
                    missing = ", ".join(missing_required_sections(markdown))
                    print(f"Generated wiki page does not match schema: {wiki_path} (missing: {missing})")
                    return 5
                markdown = fixed

            planned.append((wiki_path, markdown))
            accepted_any += 1

        if accepted_any == 0:
            print(
                f"Invalid ingest output for {raw_path}: model produced no applicable writes "
                "(it may have tried to write only index.md/log.md)."
            )
            return 4

    # Write wiki pages
    if dry_run:
        for path, _ in planned:
            print(f"Would write: {path}")
        return 0

    for path, md in planned:
        write_text(path, md)

    # Repair cross-links so Obsidian resolves them reliably, then rebuild index.
    fix_wiki_links(wiki_dir)

    # Keep index/log consistent with the llm-wiki pattern.
    rebuild_index(wiki_dir)
    append_log_entry(wiki_dir, action="ingest", summary=f"Ingested {len(planned)} raw documents.")

    print(f"Ingested {len(planned)} raw documents into {wiki_dir}/ (date={today_iso()}).")
    return 0


def _touch_index_and_log(wiki_dir: str) -> None:
    # Backwards-compat stub: index/log are now maintained via rebuild_index/append_log_entry.
    ensure_index_and_log(wiki_dir)
