#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import os
import random
import re
from dataclasses import dataclass


def _walk_md(raw_dir: str) -> list[str]:
    out: list[str] = []
    for dirpath, dirnames, filenames in os.walk(raw_dir):
        # Ignore Obsidian config folder.
        dirnames[:] = [d for d in dirnames if d != ".obsidian"]
        for name in filenames:
            if name.lower().endswith(".md"):
                out.append(os.path.join(dirpath, name))
    out.sort()
    return out


def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def _write(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.rstrip() + "\n")


def _slug(s: str) -> str:
    s = s.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "note"


@dataclass(frozen=True)
class NoteSpec:
    sample_id: str
    title: str
    tags: list[str]
    aliases: list[str]
    body: str


def _frontmatter(spec: NoteSpec) -> str:
    # Always include a stable id so even templated notes remain unique and traceable.
    sample_id = f"sample_id: {spec.sample_id}\n"
    source = "source: synthetic\n"
    alias = ""
    if spec.aliases:
        alias = "alias: [" + ", ".join(spec.aliases) + "]\n"
    tags = ""
    if spec.tags:
        tags = "tags: [" + ", ".join(spec.tags) + "]\n"
    return f"---\n{sample_id}{source}{alias}{tags}---\n\n"


def _note_text(spec: NoteSpec) -> str:
    return _frontmatter(spec) + f"# {spec.title}\n\n" + spec.body.strip() + "\n"


def _make_note(i: int, rng: random.Random) -> NoteSpec:
    n = i + 1
    sample_id = f"sample-{n:03d}"
    date = (dt.date(2026, 4, 25) - dt.timedelta(days=rng.randint(0, 90))).isoformat()

    kind = n % 8
    if kind == 0:
        title = f"Onboarding FAQ {n:03d}"
        tags = ["onboarding", "faq"]
        aliases = [f"FAQ {n:03d}"]
        body = f"""\
## Purpose
Answer common first-week questions for engineers joining Nexus.

## Questions
- Where do I start? See [[Start Here]] and [[Welcome]].
- How do I get my environment running? Start with [[The Setup Guide]].
- How do we collaborate? See [[How we work]].

## Notes
- This is a sample raw note dated {date}.
- Raw notes are inputs; the generated wiki lives in `/wiki`.

## Related
- [[Start Here]]
- [[Welcome]]
- [[The Setup Guide]]
"""
        return NoteSpec(sample_id=sample_id, title=title, tags=tags, aliases=aliases, body=body)

    if kind == 1:
        # Include n to ensure uniqueness even if multiple notes share the same date.
        title = f"Meeting Notes {date} (Core Platform #{n:03d})"
        tags = ["meeting", "core-platform"]
        aliases = [f"Core Platform Meeting {date} #{n:03d}"]
        body = f"""\
## Agenda
- Roadmap check-in (see [[Product Roadmap: Q2 & Q3 2026]])
- Infra migration status (Kubernetes / EKS)
- Testing coverage target review

## Decisions
- Capture architecture choices in [[Decisions]] as ADRs when needed.

## Action Items
- Follow up in Slack threads (async-first).
- Keep PR reviews conversational (see [[How we work]]).

## Links
- [[Our Tech Stack]]
- [[Product Roadmap: Q2 & Q3 2026]]
- [[How we work]]
"""
        return NoteSpec(sample_id=sample_id, title=title, tags=tags, aliases=aliases, body=body)

    if kind == 2:
        title = f"Runbook: Local Dev Troubleshooting {n:03d}"
        tags = ["runbook", "dev", "troubleshooting"]
        aliases = [f"Local Dev Runbook {n:03d}"]
        body = f"""\
## Symptoms
- Dependency install fails
- Docker-based local DB won't start
- Authentication to GitHub fails

## Checks
1. Confirm pnpm is installed (see [[The Setup Guide]]).
2. Confirm Docker Desktop is running.
3. If GitHub access fails, validate SSH keys and ask in `#eng-help`.

## Notes
- This is a sample operational note; validate against the real environment.

## Related
- [[The Setup Guide]]
- [[🛠️ The "Get My Machine Ready" Guide]]
"""
        return NoteSpec(sample_id=sample_id, title=title, tags=tags, aliases=aliases, body=body)

    if kind == 3:
        title = f"ADR Draft {n:03d}: Data Storage Choice"
        tags = ["adr", "decisions", "architecture"]
        aliases = [f"ADR {n:03d}"]
        body = f"""\
## Status
Draft

## Context
The stack currently uses PostgreSQL managed via Supabase (see [[Our Tech Stack]]).

## Decision
TBD

## Consequences
- TBD

## Notes
- Place finalized ADRs under `raw/Decisions/`.

## Related
- [[Decisions]]
- [[Our Tech Stack]]
"""
        return NoteSpec(sample_id=sample_id, title=title, tags=tags, aliases=aliases, body=body)

    if kind == 4:
        title = f"Service Sketch {n:03d}: Placeholder"
        tags = ["architecture", "service"]
        aliases = [f"Service Placeholder {n:03d}"]
        body = f"""\
## Purpose
Sketch a service boundary at a high level (raw note; may be incomplete).

## Responsibilities
- TBD

## Interfaces
- REST / GraphQL considerations (see [[Our Tech Stack]]).

## Dependencies
- PostgreSQL (Supabase)
- Payload CMS (if content-related)

## Notes
- This is intentionally vague; avoid assuming details not in source docs.

## Related
- [[Our Tech Stack]]
- [[Product Roadmap: Q2 & Q3 2026]]
"""
        return NoteSpec(sample_id=sample_id, title=title, tags=tags, aliases=aliases, body=body)

    if kind == 5:
        title = f"Glossary Candidate {n:03d}"
        tags = ["glossary", "terminology"]
        aliases = []
        term = rng.choice(["FCP", "EKS", "ADR", "Monorepo", "Async updates", "Payload CMS", "TanStack Query"])
        body = f"""\
## Term
{term}

## Proposed Meaning
Grounded meaning should match the source notes. See [[Our Tech Stack]] and [[Product Roadmap: Q2 & Q3 2026]].

## Notes
- Intended as a raw capture; the generated wiki glossary should normalize it.

## Related
- [[Our Tech Stack]]
- [[Start Here]]
"""
        return NoteSpec(sample_id=sample_id, title=title, tags=tags, aliases=aliases, body=body)

    if kind == 6:
        # Include n to ensure uniqueness even if multiple notes share the same date.
        title = f"Weekly Update {date} (Engineering #{n:03d})"
        tags = ["weekly-update", "engineering"]
        aliases = []
        body = f"""\
## Highlights
- Progress against Q2/Q3 initiatives (see [[Product Roadmap: Q2 & Q3 2026]]).

## Risks
- Infra migration scope and sequencing (Kubernetes / EKS).

## Next
- Keep meetings low; ship small increments (see [[How we work]]).

## Related
- [[How we work]]
- [[Product Roadmap: Q2 & Q3 2026]]
"""
        return NoteSpec(sample_id=sample_id, title=title, tags=tags, aliases=aliases, body=body)

    title = f"Note {n:03d}: Random Capture"
    tags = ["notes", "capture"]
    aliases = []
    body = f"""\
## Capture
- This is a sample raw capture note dated {date}.
- It exists to create scale for local ingest/query workflows.

## Pointers
- Use [[Start Here]] to navigate the vault.
- Reference [[Our Tech Stack]] and [[How we work]] for stable context.

## Related
- [[Start Here]]
- [[Our Tech Stack]]
- [[How we work]]
"""
    return NoteSpec(sample_id=sample_id, title=title, tags=tags, aliases=aliases, body=body)


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate sample Obsidian raw markdown notes to reach an exact count.")
    ap.add_argument("--raw-dir", default="raw", help="raw directory (default: raw)")
    ap.add_argument("--target", type=int, default=100, help="target total .md count under raw (default: 100)")
    ap.add_argument("--seed", type=int, default=1337, help="rng seed for stable output (default: 1337)")
    args = ap.parse_args()

    raw_dir = args.raw_dir
    target = args.target
    rng = random.Random(args.seed)

    existing = _walk_md(raw_dir)
    current = len(existing)
    if current > target:
        raise SystemExit(f"raw contains {current} .md files; target is {target}. Refusing to delete files.")
    if current == target:
        print(f"raw already has exactly {target} .md files.")
        return 0

    needed = target - current
    out_dir = os.path.join(raw_dir, "samples")
    os.makedirs(out_dir, exist_ok=True)

    # Avoid collisions if re-run.
    existing_names = {os.path.basename(p) for p in existing}

    made = 0
    i = 0
    while made < needed:
        spec = _make_note(i, rng)
        name = f"sample-{i+1:03d}-{_slug(spec.title)[:40]}.md"
        if name in existing_names:
            i += 1
            continue
        path = os.path.join(out_dir, name)
        _write(path, _note_text(spec))
        existing_names.add(name)
        made += 1
        i += 1

    final_count = len(_walk_md(raw_dir))
    if final_count != target:
        raise SystemExit(f"Internal error: expected {target} files, got {final_count}.")
    print(f"Generated {needed} notes under {out_dir}/. raw now has exactly {target} .md files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
