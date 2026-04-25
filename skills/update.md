# UPDATE SKILL

Reconcile the provided RAW_DOCUMENT with the existing WIKI_PAGES to ensure the wiki reflects the most up-to-date and comprehensive knowledge.

---

## Tasks

- **Incorporate New Info**: Identify any knowledge (decisions, steps, concepts) in RAW_DOCUMENT that is missing or updated since the current WIKI_PAGES were written.
- **Merge & Deduplicate**: If the new info overlaps with existing pages, merge it cleanly. Avoid creating near-duplicate pages.
- **Maintain Schema**: Every write must strictly follow `schema/wiki-schema.md` (H1 title, Purpose, Related Pages).
- **Link Integrity**: Repair or add `[[Wikilinks]]` so the wiki stays interlinked and navigable in Obsidian.
- **Consistency**: Keep the tone and level of detail consistent with existing pages while expanding content.

---

## Rules

- **Grounding**: Use ONLY information from RAW_DOCUMENT and the provided WIKI_PAGES.
- **Persistence**: Never delete important knowledge unless it is explicitly superseded by newer info in the RAW_DOCUMENT.
- **No Placeholders**: Do not use "...", "[...]", or "TBD" for existing content; provide the full, updated page markdown.
- **JSON Only**: Output must be valid JSON in the requested shape.
