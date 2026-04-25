# INGEST SKILL

Convert raw documents into structured wiki pages.

---

## Steps

1. Read raw document
2. Extract:
   - services
   - architecture
   - flows
3. Normalize structure
4. Create/update wiki pages (llm-wiki: durable summaries/entities/concepts/decisions/runbooks)
5. Add/repair Obsidian wikilinks between pages
6. If you reference a concept/page that does not exist yet, create it in the same run (avoid broken links)
6. Store in /wiki

---

## Rules

- No duplication
- Always follow wiki schema
- Always structure system-level knowledge
- Do NOT copy raw verbatim; synthesize grounded wiki content
