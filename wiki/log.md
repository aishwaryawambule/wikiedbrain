# Wiki Log

## Purpose
Track major ingests and structural updates that change the wiki meaningfully.

## Architecture / Flow
This file is append-only. Each entry records date, action, and summary of what changed.

## Components
- Entry format: `## [YYYY-MM-DD] action | summary`

## Dependencies
- [[index]] for navigation context
- affected wiki pages referenced by entries

## Data Flow
1. A meaningful ingest/update happens.
2. Pages are created/updated.
3. A log entry is appended.

## Notes
- Do not log typo-only changes.
- Log initialized: 2026-04-25.

### Entries

## Related Pages
- [[index]]
## [2026-04-25] ingest | Ingested 11 raw documents.
## [2026-04-25] update | Reconciled 1 raw documents.
