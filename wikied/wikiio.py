from __future__ import annotations

import datetime as _dt
import os
import re
from dataclasses import dataclass


_LINK_RE = re.compile(r"\[\[([^\]]+)\]\]")


def list_md_files(root: str, *, exclude_hidden: bool = True) -> list[str]:
    out: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        if exclude_hidden:
            dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for name in filenames:
            if name.startswith("."):
                continue
            if not name.lower().endswith(".md"):
                continue
            out.append(os.path.join(dirpath, name))
    out.sort()
    return out


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def write_text(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.rstrip() + "\n")


def today_iso() -> str:
    return _dt.date.today().isoformat()


def extract_wikilinks(md: str) -> set[str]:
    return {m.group(1).strip() for m in _LINK_RE.finditer(md)}


@dataclass(frozen=True)
class WikiPage:
    filename: str
    content: str


REQUIRED_SECTIONS = [
    "## Related Pages",
]

def _split_frontmatter(md: str) -> tuple[str | None, str]:
    """
    Minimal YAML frontmatter splitter: returns (frontmatter_including_delims_or_none, body).
    """
    if not md.startswith("---\n"):
        return None, md
    end = md.find("\n---\n", 4)
    if end == -1:
        return None, md
    fm = md[: end + len("\n---\n")]
    body = md[end + len("\n---\n") :]
    return fm, body


def _first_h1_title(md: str) -> str:
    for line in md.splitlines():
        if line.startswith("# "):
            t = line[2:].strip()
            if "\\n" in t:
                t = t.split("\\n", 1)[0].strip()
            if "\\t" in t:
                t = t.replace("\\t", " ").strip()
            return t
    return ""


def has_required_structure(md: str) -> bool:
    _, body = _split_frontmatter(md.lstrip("\ufeff"))
    if not body.lstrip().startswith("# "):
        return False
    return all(section in md for section in REQUIRED_SECTIONS)


def missing_required_sections(md: str) -> list[str]:
    missing: list[str] = []
    _, body = _split_frontmatter(md.lstrip("\ufeff"))
    if not body.lstrip().startswith("# "):
        missing.append("# Title")
    for section in REQUIRED_SECTIONS:
        if section not in md:
            missing.append(section)
    return missing


def normalize_to_schema(md: str, *, suggested_title: str | None = None) -> str:
    """
    Minimal, non-destructive normalization:
    - ensure there is an H1 title (inject one if missing)
    - ensure all REQUIRED_SECTIONS exist (append missing headings at the end)

    This keeps the schema "dynamic": we do not force a single template or strip
    sections that exist in the source/model output.
    """
    s = md.lstrip("\ufeff")
    fm, body = _split_frontmatter(s)
    body2 = body.lstrip()
    if not body2.startswith("# "):
        title = (suggested_title or "").strip() or _first_h1_title(body) or "Untitled"
        injected = f"# {title}\n\n" + body2
        s = (fm or "") + injected
    else:
        s = (fm or "") + body2

    for heading in REQUIRED_SECTIONS:
        if heading not in s:
            s = s.rstrip() + f"\n\n{heading}\n- (none)\n"
    return s.rstrip() + "\n"


def default_index_markdown(*, today: str) -> str:
    # Keep links minimal to avoid broken-link lint on a fresh wiki.
    return (
        "# Wiki Index\n\n"
        "## Purpose\n"
        "Provide the canonical navigation map for the generated wiki.\n\n"
        "## Architecture / Flow\n"
        "When answering questions:\n"
        "1. Start here.\n"
        "2. Open the most relevant topic pages.\n"
        "3. Follow cross-links in Related Pages.\n"
        "4. Use [[log]] when chronology matters.\n\n"
        "## Components\n"
        "- This page is the entrypoint for navigation.\n"
        "- The rest of `/wiki` contains topic pages produced by ingest/update.\n\n"
        "## Dependencies\n"
        "- `/wiki` markdown pages\n"
        "- `/raw` sources (immutable)\n\n"
        "## Data Flow\n"
        "1. Ingest reads `/raw` and writes/updates `/wiki` pages.\n"
        "2. Update reconciles changed raw knowledge with existing `/wiki` pages.\n"
        "3. Queries start from this index and drill into linked pages.\n\n"
        "## Notes\n"
        f"- Last full ingest reflected here: {today}.\n\n"
        "## Related Pages\n"
        "- [[log]]\n"
    )


def default_log_markdown(*, today: str) -> str:
    return (
        "# Wiki Log\n\n"
        "## Purpose\n"
        "Track major ingests and structural updates that change the wiki meaningfully.\n\n"
        "## Architecture / Flow\n"
        "This file is append-only. Each entry records date, action, and summary of what changed.\n\n"
        "## Components\n"
        "- Entry format: `YYYY-MM-DD | ACTION | summary`\n\n"
        "## Dependencies\n"
        "- [[index]] for navigation context\n"
        "- affected wiki pages referenced by entries\n\n"
        "## Data Flow\n"
        "1. A meaningful ingest/update happens.\n"
        "2. Pages are created/updated.\n"
        "3. A log entry is appended.\n\n"
        "## Notes\n"
        "- Do not log typo-only changes.\n"
        f"- Log initialized: {today}.\n\n"
        "### Entries\n"
        "\n"
        "## Related Pages\n"
        "- [[index]]\n"
    )


def ensure_index_and_log(wiki_dir: str) -> None:
    """
    Ensure `wiki/index.md` and `wiki/log.md` exist and satisfy the wiki schema.
    """
    os.makedirs(wiki_dir, exist_ok=True)
    index_path = os.path.join(wiki_dir, "index.md")
    log_path = os.path.join(wiki_dir, "log.md")
    today = today_iso()

    if not os.path.exists(index_path):
        write_text(index_path, default_index_markdown(today=today))
    if not os.path.exists(log_path):
        write_text(log_path, default_log_markdown(today=today))


def _extract_title(md: str) -> str:
    _, body = _split_frontmatter(md)
    return _first_h1_title(body)


def _extract_purpose_one_liner(md: str) -> str:
    """
    Best-effort: pull the first non-empty line after "## Purpose" until the next "## ".
    """
    lines = md.splitlines()
    try:
        i = lines.index("## Purpose")
    except ValueError:
        return ""

    out: list[str] = []
    for line in lines[i + 1 :]:
        if line.startswith("## "):
            break
        s = line.strip()
        if not s or s.startswith(">"):
            continue
        if s.startswith(("-", "*")):
            s = s.lstrip("-* ").strip()
        out.append(s)
        if out:
            break
    return out[0] if out else ""


def rebuild_index(wiki_dir: str) -> None:
    """
    Rebuild `wiki/index.md` as a content-oriented catalog of wiki pages.

    This intentionally overwrites the index so it stays machine-updated and consistent.
    """
    ensure_index_and_log(wiki_dir)
    today = today_iso()

    pages = [
        p
        for p in list_md_files(wiki_dir, exclude_hidden=True)
        if os.path.basename(p).lower().endswith(".md") and os.path.basename(p) not in {"index.md", "log.md"}
    ]

    entries: list[tuple[str, str, str]] = []
    for p in pages:
        rel = os.path.relpath(p, wiki_dir).replace(os.path.sep, "/")
        stem = rel[:-3] if rel.lower().endswith(".md") else rel
        md = read_text(p)
        title = _extract_title(md) or stem
        purpose = _extract_purpose_one_liner(md)
        entries.append((stem, title, purpose))

    entries.sort(key=lambda t: t[0])

    lines: list[str] = []
    lines.append("# Wiki Index\n")
    lines.append("## Purpose\n")
    lines.append("Provide the canonical navigation map for the generated wiki.\n")
    lines.append("## Architecture / Flow\n")
    lines.append("When answering questions:\n")
    lines.append("1. Start here.\n")
    lines.append("2. Open the most relevant topic pages.\n")
    lines.append("3. Follow cross-links in Related Pages.\n")
    lines.append("4. Use [[log]] when chronology matters.\n")
    lines.append("\n")
    lines.append("## Components\n")
    if entries:
        lines.append("All pages (auto-generated):\n")
        for stem, title, purpose in entries:
            if purpose:
                lines.append(f"- [[{stem}|{title}]]: {purpose}\n")
            else:
                lines.append(f"- [[{stem}|{title}]]\n")
    else:
        lines.append("- (No pages yet; run ingest.)\n")
    lines.append("\n")
    lines.append("## Dependencies\n")
    lines.append("- `/wiki` markdown pages\n")
    lines.append("- `/raw` sources (immutable)\n")
    lines.append("\n")
    lines.append("## Data Flow\n")
    lines.append("1. Ingest reads `/raw` and writes/updates `/wiki` pages.\n")
    lines.append("2. Update reconciles changed raw knowledge with existing `/wiki` pages.\n")
    lines.append("3. Queries start from this index and drill into linked pages.\n")
    lines.append("\n")
    lines.append("## Notes\n")
    lines.append(f"- Last full ingest reflected here: {today}.\n")
    lines.append("\n")
    lines.append("## Related Pages\n")
    lines.append("- [[log]]\n")

    write_text(os.path.join(wiki_dir, "index.md"), "".join(lines))


def append_log_entry(wiki_dir: str, *, action: str, summary: str) -> None:
    """
    Append a parseable, chronological entry to `wiki/log.md`.
    """
    ensure_index_and_log(wiki_dir)
    log_path = os.path.join(wiki_dir, "log.md")
    today = today_iso()

    content = read_text(log_path)
    marker = f"## [{today}] {action}"
    if marker in content:
        return

    # Keep entries under Notes so the page remains schema-compliant.
    if "## Notes" not in content:
        content = content.rstrip() + "\n\n## Notes\n\n"
    if "### Entries" not in content:
        content = content.rstrip() + "\n\n### Entries\n"

    content = content.rstrip() + f"\n{marker} | {summary}\n"
    write_text(log_path, content)
