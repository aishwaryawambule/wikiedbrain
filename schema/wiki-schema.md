# Wiki Page Schema

## Purpose
Define the minimal structure and linking conventions for pages under `/wiki`.

This schema is intentionally **dynamic**: wiki pages may take different shapes
(guides, runbooks, ADRs, meeting notes, etc.) and should reflect the raw sources.

## Required Structure
- Exactly one H1 title at the top: `# ...`
- A `## Related Pages` section (can be empty)

## Grounding Requirement
- All wiki content must be consistent with the corresponding `/raw` document(s).
- Do not invent facts, decisions, architecture, names, or links not supported by raw/wiki.

## Linking Conventions (Obsidian)
- Use `[[wikilinks]]` (optionally `[[note_id|Display]]`) so links resolve in Obsidian.
- Prefer stable link targets. If multiple notes could match a title, link by note id.
