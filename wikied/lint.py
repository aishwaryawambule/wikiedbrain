from __future__ import annotations

import os

from .linkutil import extract_aliases_from_frontmatter, normalize_ref, split_frontmatter
from .linkfix import fix_wiki_links
from .wikiio import REQUIRED_SECTIONS, extract_wikilinks, list_md_files, read_text, write_text
from .wikiio import rebuild_index


def _stub_filename_for_title(title: str) -> str | None:
    slug = normalize_ref(title)
    if not slug:
        return None
    # normalize_ref may include '/', but link titles should map to a single note in most vaults.
    slug = slug.replace("/", "-")
    return f"{slug}.md"


def _ensure_stub_pages(wiki_dir: str, missing_titles: set[str]) -> None:
    # Back-compat: previous signature used a set. Keep behavior.
    for t in sorted(missing_titles):
        fn = _stub_filename_for_title(t)
        if fn is None:
            continue
        path = os.path.join(wiki_dir, fn)
        if os.path.exists(path):
            continue
        md = (
            f"# {t}\n\n"
            "## Purpose\n"
            "Auto-created placeholder page (via `wikiedbrain lint --fix`) because other wiki pages link here.\n\n"
            "## Notes\n"
            "- Content not yet available in wiki. Run `wikiedbrain update` after ingesting relevant raw sources.\n\n"
            "## Related Pages\n"
            "- (none)\n"
        )
        write_text(path, md)


def _ensure_stub_pages_with_backlinks(wiki_dir: str, missing: dict[str, set[str]]) -> None:
    """
    missing: target_title -> set(referrer_note_ids)
    """
    for title, refs in sorted(missing.items(), key=lambda t: t[0].lower()):
        fn = _stub_filename_for_title(title)
        if fn is None:
            continue
        path = os.path.join(wiki_dir, fn)
        if os.path.exists(path):
            continue
        refs_sorted = sorted(r for r in refs if r)
        backlinks = "\n".join(f"- [[{r}]]" for r in refs_sorted) if refs_sorted else "- (none)"
        md = (
            f"# {title}\n\n"
            "## Purpose\n"
            "Auto-created placeholder page (via `wikiedbrain lint --fix`) because other wiki pages link here.\n\n"
            "## Notes\n"
            "- This page exists to eliminate broken links in Obsidian.\n"
            "- Content is currently a placeholder grounded only in existing wiki references.\n"
            "- Enrich this page by ingesting the relevant raw sources and running `wikiedbrain update`.\n\n"
            "## Related Pages\n"
            f"{backlinks}\n"
        )
        write_text(path, md)


def lint_command(*, wiki_dir: str, fix: bool) -> int:
    if fix:
        # Safe, local auto-repairs:
        # - ensure/repair Related Pages sections + rewrite resolvable links (Obsidian-friendly)
        # - keep index consistent with current files
        fix_wiki_links(wiki_dir)
        rebuild_index(wiki_dir)

    pages = [p for p in list_md_files(wiki_dir, exclude_hidden=True) if os.path.basename(p).endswith(".md")]
    if not pages:
        print(f"No wiki pages under {wiki_dir!r}.")
        return 2

    issues: list[str] = []
    # Support both "note id" links like [[samples/foo]] and basename-only links like [[foo]].
    by_id: dict[str, str] = {}
    for p in pages:
        rel = os.path.relpath(p, wiki_dir).replace(os.path.sep, "/")
        note_id = rel[:-3] if rel.lower().endswith(".md") else rel
        by_id[note_id] = p
        by_id[os.path.basename(note_id)] = p
        # Obsidian resolves [[Title]] by note title and aliases as well; include those in lint.
        md = read_text(p)
        fm, body = split_frontmatter(md)
        title = ""
        for line in body.splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
                break
        if title:
            by_id[title] = p
        for a in extract_aliases_from_frontmatter(fm):
            by_id[a] = p
    by_norm = {normalize_ref(k): v for k, v in by_id.items()}

    def _note_id(p: str) -> str:
        rel = os.path.relpath(p, wiki_dir).replace(os.path.sep, "/")
        return rel[:-3] if rel.lower().endswith(".md") else rel

    # Optionally create stub pages for still-missing link targets.
    if fix:
        missing_map: dict[str, set[str]] = {}
        for p in pages:
            ref_note_id = _note_id(p)
            md = read_text(p)
            for link in extract_wikilinks(md):
                target = link.split("|", 1)[0].strip()
                target = target.split("#", 1)[0].strip()
                if not target:
                    continue
                if normalize_ref(target) not in by_norm:
                    missing_map.setdefault(target, set()).add(ref_note_id)
        if missing_map:
            _ensure_stub_pages_with_backlinks(wiki_dir, missing_map)
            # Re-run fix pass now that new pages exist so links can be rewritten to stable note ids.
            fix_wiki_links(wiki_dir)
            rebuild_index(wiki_dir)
            pages = [p for p in list_md_files(wiki_dir, exclude_hidden=True) if os.path.basename(p).endswith(".md")]
            by_id = {}
            for p in pages:
                rel = os.path.relpath(p, wiki_dir).replace(os.path.sep, "/")
                note_id = rel[:-3] if rel.lower().endswith(".md") else rel
                by_id[note_id] = p
                by_id[os.path.basename(note_id)] = p
                md = read_text(p)
                fm, body = split_frontmatter(md)
                title = ""
                for line in body.splitlines():
                    if line.startswith("# "):
                        title = line[2:].strip()
                        break
                if title:
                    by_id[title] = p
                for a in extract_aliases_from_frontmatter(fm):
                    by_id[a] = p
            by_norm = {normalize_ref(k): v for k, v in by_id.items()}

        # Upgrade tiny stub pages into useful placeholders using backlinks info.
        backlinks: dict[str, set[str]] = {}
        for p in pages:
            src_id = _note_id(p)
            md = read_text(p)
            for link in extract_wikilinks(md):
                target = link.split("|", 1)[0].strip()
                target = target.split("#", 1)[0].strip()
                if not target:
                    continue
                dest_path = by_norm.get(normalize_ref(target))
                if not dest_path:
                    continue
                dest_id = _note_id(dest_path)
                if dest_id == src_id:
                    continue
                backlinks.setdefault(dest_id, set()).add(src_id)

        for p in pages:
            if os.path.basename(p) in {"index.md", "log.md"}:
                continue
            nid = _note_id(p)
            md = read_text(p)
            # Heuristic: a stub usually only has title + related pages and is very short.
            if "## Purpose" in md:
                continue
            if len(md.strip()) > 220:
                continue
            refs = sorted(backlinks.get(nid, set()))
            if not refs:
                continue
            # Insert placeholder content right after the H1.
            lines = md.splitlines(True)
            out: list[str] = []
            inserted = False
            for i, line in enumerate(lines):
                out.append(line)
                if not inserted and line.startswith("# "):
                    # Ensure a blank line then insert.
                    if i + 1 < len(lines) and lines[i + 1].strip():
                        out.append("\n")
                    out.append(
                        "\n## Purpose\n"
                        "Auto-created / auto-maintained placeholder page to avoid broken links.\n\n"
                        "## Notes\n"
                        "- Content not yet available in wiki beyond what other pages reference.\n"
                        "- Enrich by ingesting relevant raw sources and running `wikiedbrain update`.\n\n"
                    )
                    inserted = True
            md2 = "".join(out)
            # Ensure backlinks are present in Related Pages.
            md2 = md2.rstrip() + "\n"
            if "## Related Pages" not in md2:
                md2 += "\n## Related Pages\n"
            for r in refs:
                if f"[[{r}]]" not in md2:
                    md2 += f"- [[{r}]]\n"
            write_text(p, md2)

        # One more normalization pass in case we introduced new resolvable titles.
        fix_wiki_links(wiki_dir)
        rebuild_index(wiki_dir)

    for p in pages:
        name = os.path.basename(p)
        md = read_text(p)
        _fm, _body = split_frontmatter(md.lstrip("\ufeff"))
        if not _body.lstrip().startswith("# "):
            issues.append(f"{name}: missing H1 title")
        for section in REQUIRED_SECTIONS:
            if section not in md:
                issues.append(f"{name}: missing section {section!r}")
        for link in extract_wikilinks(md):
            target = link.split("|", 1)[0].strip()
            target = target.split("#", 1)[0].strip()
            if not target:
                continue
            if normalize_ref(target) not in by_norm:
                issues.append(f"{name}: broken link [[{link}]]")

    if not issues:
        print("No lint issues found.")
        return 0

    print("Issues:")
    for i in issues:
        print(f"- {i}")
    return 1
