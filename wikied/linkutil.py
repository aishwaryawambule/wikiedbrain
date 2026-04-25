from __future__ import annotations

import os
import re


_WIKILINK_RE = re.compile(r"\[\[([^\]]+)\]\]")


def split_frontmatter(md: str) -> tuple[str | None, str]:
    if not md.startswith("---\n"):
        return None, md
    end = md.find("\n---\n", 4)
    if end == -1:
        return None, md
    fm = md[: end + len("\n---\n")]
    body = md[end + len("\n---\n") :]
    return fm, body


def extract_h1_title(md: str) -> str:
    for line in md.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def strip_leading_symbolic_prefix(s: str) -> str:
    return re.sub(r"^[^A-Za-z0-9]+", "", s).strip()


def extract_aliases_from_frontmatter(frontmatter: str | None) -> list[str]:
    if not frontmatter:
        return []
    lines = frontmatter.splitlines()
    if lines and lines[0].strip() == "---":
        lines = lines[1:]
    if lines and lines[-1].strip() == "---":
        lines = lines[:-1]

    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^(alias|aliases)\s*:\s*(.*)\s*$", line)
        if not m:
            i += 1
            continue
        rest = m.group(2).strip()
        if rest.startswith("[") and rest.endswith("]"):
            inner = rest[1:-1].strip()
            if inner:
                out.extend([p.strip().strip("\"'") for p in inner.split(",") if p.strip()])
            i += 1
            continue
        if rest:
            out.append(rest.strip().strip("\"'"))
            i += 1
            continue
        i += 1
        while i < len(lines):
            li = lines[i]
            m2 = re.match(r"^\s*-\s*(.+?)\s*$", li)
            if not m2:
                break
            out.append(m2.group(1).strip().strip("\"'"))
            i += 1

    seen: set[str] = set()
    deduped: list[str] = []
    for a in out:
        if not a or a in seen:
            continue
        seen.add(a)
        deduped.append(a)
    return deduped


def normalize_ref(s: str) -> str:
    s = s.strip()
    s = s.replace("\\", "/")
    if s.lower().endswith(".md"):
        s = s[: -3]
    s = s.split("#", 1)[0].strip()
    s = s.strip("`\"'")
    s = s.replace("_", "-")
    s = re.sub(r"\s+", " ", s).strip()
    s = s.lower()
    # Keep path separators and '-' for note ids. Put '-' last to avoid range issues.
    s = re.sub(r"[^a-z0-9/\\\\ -]+", "", s)
    s = s.replace(" ", "-")
    s = re.sub(r"-{2,}", "-", s)
    return s.strip("-")


def note_id_for_path(wiki_dir: str, path: str) -> str:
    rel = os.path.relpath(path, wiki_dir).replace(os.path.sep, "/")
    if rel.lower().endswith(".md"):
        rel = rel[:-3]
    return rel


def extract_wikilinks(md: str) -> list[str]:
    return [m.group(1).strip() for m in _WIKILINK_RE.finditer(md)]


def rewrite_wikilinks(md: str, *, resolver: callable) -> str:
    lines = md.splitlines(True)
    out: list[str] = []
    in_fence = False
    for line in lines:
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            out.append(line)
            continue
        if in_fence:
            out.append(line)
            continue

        def _sub(m: re.Match[str]) -> str:
            inner = m.group(1)
            repl = resolver(inner)
            if repl is None:
                return m.group(0)
            return f"[[{repl}]]"

        out.append(_WIKILINK_RE.sub(_sub, line))
    return "".join(out)

