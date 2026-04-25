from __future__ import annotations

import os
from dataclasses import dataclass

from .wikiio import read_text


@dataclass(frozen=True)
class PromptBundle:
    brain: str
    schema: str
    ingest_skill: str
    query_skill: str
    update_skill: str


def load_prompts(repo_root: str) -> PromptBundle:
    """
    Uses the repo's markdown files as the canonical prompt source.
    """
    brain_path = os.path.join(repo_root, "claude.md")
    schema_path = os.path.join(repo_root, "schema", "wiki-schema.md")
    ingest_skill_path = os.path.join(repo_root, "skills", "ingest.md")
    query_skill_path = os.path.join(repo_root, "skills", "query.md")
    update_skill_path = os.path.join(repo_root, "skills", "update.md")

    return PromptBundle(
        brain=read_text(brain_path),
        schema=read_text(schema_path),
        ingest_skill=read_text(ingest_skill_path),
        query_skill=read_text(query_skill_path),
        update_skill=read_text(update_skill_path),
    )


def build_ingest_messages(*, repo_root: str, raw_path: str, raw_text: str) -> list[dict[str, str]]:
    prompts = load_prompts(repo_root)
    return [
        {"role": "system", "content": prompts.brain + "\n\n" + prompts.schema},
        {
            "role": "user",
            "content": (
                prompts.ingest_skill
                + "\n\n"
                + "Task: Ingest the raw document into the wiki (llm-wiki pattern).\n"
                + "- You may create new wiki pages and/or update existing pages.\n"
                + "- Prefer durable summaries, entities, concepts, decisions, runbooks, and navigation pages.\n"
                + "- Do NOT copy the raw document verbatim; synthesize and structure it.\n\n"
                + "Output MUST be valid JSON only (no prose, no markdown fences), shaped as:\n"
                + "{\n"
                + '  "writes": [\n'
                + "    {\n"
                + '      "filename": "some_page.md",\n'
                + '      "markdown": "# Title\\n\\n... (full page markdown)"\n'
                + "    }\n"
                + "  ]\n"
                + "}\n\n"
                + "Constraints:\n"
                + "- You MUST output writes[] (even if there is only 1 write).\n"
                + "- The markdown must fully comply with the wiki page schema.\n"
                + "- The markdown MUST include all required headings defined in `schema/wiki-schema.md`.\n"
                + "- Use ONLY information grounded in the raw document text.\n"
                + "- Prefer stable titles. Avoid emojis in the wiki title.\n"
                + "- Filenames must be safe relative paths under /wiki and end with .md.\n"
                + "- Do NOT use placeholder filenames like 'snake_case.md' or 'your_page_name.md' literally.\n"
                + "- Do NOT include `index.md` or `log.md` in writes[]; the engine maintains them.\n"
                + "- Add meaningful wikilinks so navigation via `wiki/index.md` works.\n"
            ),
        },
        {"role": "user", "content": f"RAW_PATH: {raw_path}\n\nRAW_DOCUMENT:\n{raw_text}"},
    ]


def build_query_messages(
    *,
    repo_root: str,
    question: str,
    wiki_bundle: str,
) -> list[dict[str, str]]:
    prompts = load_prompts(repo_root)
    return [
        {"role": "system", "content": prompts.brain},
        {
            "role": "user",
            "content": prompts.query_skill
            + "\n\n"
            + "Task: Answer the user's question using ONLY the provided wiki pages.\n"
            + "- Start from `index.md` when present (navigation).\n"
            + "- Use `log.md` when the question is about recency/timeline/history.\n"
            + 'If missing, respond exactly: "Not available in wiki."\n'
            + "Include a References section listing the wiki filenames used.\n",
        },
        {"role": "user", "content": f"QUESTION:\n{question}\n\nWIKI_PAGES:\n\n{wiki_bundle}"},
    ]


def build_update_messages(
    *,
    repo_root: str,
    raw_path: str,
    raw_text: str,
    wiki_bundle: str,
    today: str,
) -> list[dict[str, str]]:
    prompts = load_prompts(repo_root)
    return [
        {"role": "system", "content": prompts.brain + "\n\n" + prompts.schema},
        {
            "role": "user",
            "content": (
                prompts.update_skill
                + "\n\n"
                + "Task: Reconcile the raw document with the existing wiki pages.\n"
                + "You may update existing pages and/or create new ones, but avoid duplication.\n"
                + "Output MUST be valid JSON only (no prose, no markdown fences), shaped as:\n"
                + "{\n"
                + '  "writes": [\n'
                + "    {\n"
                + '      "filename": "your_page_name.md",\n'
                + '      "markdown": "# Title\\n\\n## Purpose\\n... (full page markdown)"\n'
                + "    }\n"
                + "  ]\n"
                + "}\n\n"
                + "Constraints:\n"
                + "- You MUST output writes[] (even if there is only 1 write).\n"
                + "- The markdown for every write must fully comply with the wiki page schema.\n"
                + "- The markdown MUST include all required headings defined in `schema/wiki-schema.md`.\n"
                + "- Use ONLY information grounded in RAW_DOCUMENT and the provided WIKI_PAGES.\n"
                + "- Prefer merging into existing pages over creating near-duplicates.\n"
                + "- Maintain/repair wikilinks in Related Pages.\n"
                + "- `index.md` (navigation) and `log.md` (chronology) are first-class wiki files, but the engine maintains them; do NOT include them in writes[].\n"
                + "- Do NOT use placeholder filenames like 'snake_case.md' or 'your_page_name.md' literally.\n"
                + f"- Today's date is {today}.\n"
            ),
        },
        {"role": "user", "content": f"WIKI_PAGES (Existing Content):\n\n{wiki_bundle}"},
        {"role": "user", "content": f"RAW_PATH: {raw_path}\n\nRAW_DOCUMENT (New Source):\n{raw_text}"},
    ]
