from __future__ import annotations

from .linkutil import split_frontmatter


def ensure_source_raw(md: str, *, source_raw: str) -> str:
    """
    Ensure the markdown has YAML frontmatter containing `source_raw: ...`.
    Non-destructive: preserves existing frontmatter as-is (except updating/adding source_raw).
    """
    fm, body = split_frontmatter(md)
    if fm is None:
        return f"---\nsource_raw: {source_raw}\n---\n\n{body.lstrip()}\n"

    lines = fm.splitlines()
    if not lines or lines[0].strip() != "---":
        return f"---\nsource_raw: {source_raw}\n---\n\n{md.lstrip()}\n"

    # Strip delimiters.
    inner = lines[1:]
    if inner and inner[-1].strip() == "---":
        inner = inner[:-1]

    out: list[str] = ["---"]
    wrote = False
    for line in inner:
        if line.strip().startswith("source_raw:"):
            out.append(f"source_raw: {source_raw}")
            wrote = True
        else:
            out.append(line)
    if not wrote:
        out.insert(1, f"source_raw: {source_raw}")
    out.append("---")
    fm2 = "\n".join(out).rstrip() + "\n"
    return fm2 + body.lstrip("\n")

