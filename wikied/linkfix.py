from __future__ import annotations

import os

from .linkutil import (
    extract_aliases_from_frontmatter,
    extract_h1_title,
    extract_wikilinks,
    normalize_ref,
    note_id_for_path,
    rewrite_wikilinks,
    split_frontmatter,
    strip_leading_symbolic_prefix,
)
from .wikiio import list_md_files, read_text, write_text


_STOP_TOKENS = {
    "a",
    "an",
    "and",
    "for",
    "in",
    "of",
    "on",
    "our",
    "the",
    "to",
    "with",
}


def _tokens(s: str) -> set[str]:
    n = normalize_ref(s)
    if not n:
        return set()
    toks = {t for t in n.replace("/", "-").split("-") if t and t not in _STOP_TOKENS}
    return toks


def _ensure_related_pages(md: str, *, related_targets: list[str]) -> str:
    if "## Related Pages" not in md:
        md2 = md.rstrip() + "\n\n## Related Pages\n"
        if not related_targets:
            return md2 + "- (none)\n"
        for t in related_targets:
            md2 += f"- [[{t}]]\n"
        return md2

    # Append missing links into existing section.
    lines = md.splitlines(True)
    out: list[str] = []
    i = 0
    in_related = False
    existing: set[str] = set()
    related_start = None
    related_end = None

    while i < len(lines):
        line = lines[i]
        if line.strip() == "## Related Pages":
            in_related = True
            related_start = i
            i += 1
            continue
        if in_related and line.startswith("## "):
            related_end = i
            in_related = False
        if in_related:
            # Collect existing wikilink targets in this section.
            for inner in extract_wikilinks(line):
                tgt = inner.split("|", 1)[0].strip()
                tgt = tgt.split("#", 1)[0].strip()
                if tgt:
                    existing.add(tgt)
        i += 1

    if related_start is None:
        return md
    if related_end is None:
        related_end = len(lines)

    # Rebuild with appended missing targets at end of section.
    out.extend(lines[:related_end])
    missing = [t for t in related_targets if t not in existing]
    if missing:
        # Ensure section ends with newline before we append.
        if out and not out[-1].endswith("\n"):
            out[-1] += "\n"
        for t in missing:
            out.append(f"- [[{t}]]\n")
    out.extend(lines[related_end:])
    return "".join(out)


def fix_wiki_links(wiki_dir: str) -> None:
    """
    Post-pass over /wiki that:
    - rewrites [[Title]] to [[note_id|Title]] when it can be resolved uniquely via title/aliases
    - ensures every page has a "## Related Pages" section and keeps it populated with outgoing links
    """
    pages = [p for p in list_md_files(wiki_dir, exclude_hidden=True) if p.lower().endswith(".md")]
    if not pages:
        return

    # Build resolution map: normalized ref -> unique note_ids
    by_norm_set: dict[str, set[str]] = {}
    note_tokens: dict[str, set[str]] = {}  # note_id -> token_set (merged)
    for p in pages:
        if os.path.basename(p) in {"index.md", "log.md"}:
            continue
        md = read_text(p)
        fm, body = split_frontmatter(md)
        title = extract_h1_title(body) or note_id_for_path(wiki_dir, p)
        aliases = extract_aliases_from_frontmatter(fm)
        stripped = strip_leading_symbolic_prefix(title)
        keys = [note_id_for_path(wiki_dir, p), os.path.basename(note_id_for_path(wiki_dir, p)), title, stripped, *aliases]
        nid = note_id_for_path(wiki_dir, p)
        tok: set[str] = set()
        for k in keys:
            nk = normalize_ref(k)
            if not nk:
                continue
            by_norm_set.setdefault(nk, set()).add(nid)
            tok |= _tokens(k)
        note_tokens.setdefault(nid, set()).update(tok)

    by_norm: dict[str, list[str]] = {k: sorted(v) for k, v in by_norm_set.items()}
    note_meta: list[tuple[str, set[str]]] = [(nid, toks) for nid, toks in note_tokens.items()]

    def resolve(inner: str, *, current_note_id: str) -> str | None:
        inner = inner.strip()
        if not inner or inner.startswith("^"):
            return None

        if "|" in inner:
            raw_target, display = inner.split("|", 1)
            display = display.strip()
        else:
            raw_target, display = inner, ""

        raw_target = raw_target.strip()
        base, anchor = (raw_target.split("#", 1) + [""])[:2]
        anchor = f"#{anchor}" if anchor else ""

        cands = by_norm.get(normalize_ref(base), [])
        nid: str | None = None
        if len(cands) == 1:
            nid = cands[0]
        else:
            # Fallback: conservative token overlap match against titles/aliases/note ids.
            tt = _tokens(base)
            if len(tt) >= 2:
                scored: list[tuple[int, str]] = []
                for cand_id, cand_tokens in note_meta:
                    score = len(tt & cand_tokens)
                    if score:
                        scored.append((score, cand_id))
                scored.sort(reverse=True)
                if scored:
                    best_score, best_id = scored[0]
                    second = scored[1][0] if len(scored) > 1 else -1
                    # Require a clear winner and meaningful overlap.
                    if best_score >= 2 and best_score > second:
                        nid = best_id
        if nid is None:
            return None
        if nid == current_note_id:
            return None

        tgt = f"{nid}{anchor}"
        if display:
            return f"{tgt}|{display}"
        if base.strip() and base.strip() != nid:
            return f"{tgt}|{base.strip()}"
        return tgt

    for p in pages:
        if os.path.basename(p) in {"index.md", "log.md"}:
            continue
        note_id = note_id_for_path(wiki_dir, p)
        md = read_text(p)

        # Related Pages targets are the resolved outgoing link targets (note_ids).
        outgoing: set[str] = set()

        def _resolver(inner: str) -> str | None:
            repl = resolve(inner, current_note_id=note_id)
            if repl is None:
                return None
            tgt = repl.split("|", 1)[0].strip()
            tgt2 = tgt.split("#", 1)[0].strip()
            if tgt2 and tgt2 != note_id:
                outgoing.add(tgt2)
            return repl

        md2 = rewrite_wikilinks(md, resolver=_resolver)
        related_targets = sorted(outgoing)
        md2 = _ensure_related_pages(md2, related_targets=related_targets)

        if md2 != md:
            write_text(p, md2)
