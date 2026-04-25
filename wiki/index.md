# Wiki Index
## Purpose
Provide the canonical navigation map for the generated wiki.
## Architecture / Flow
When answering questions:
1. Start here.
2. Open the most relevant topic pages.
3. Follow cross-links in Related Pages.
4. Use [[log]] when chronology matters.

## Components
All pages (auto-generated):
- [[decision-log|🧠 Nexus – Design Decisions Log]]: This document tracks key architectural and product decisions made at Nexus.
- [[decisions|Decisions]]: Auto-created placeholder page (via `wikiedbrain lint --fix`) because other wiki pages link here.
- [[how_we_work|How we work (The Unwritten Rules)]]
- [[local_dev_troubleshooting_002|Runbook: Local Dev Troubleshooting 002]]
- [[meeting-notes-2026-02-05|Meeting Notes 2026-02-05 (Core Platform #001)]]
- [[project-roadmap|Project Roadmap: Q2 & Q3 2026]]
- [[sample-003-adr-draft-003-data-storage-choice|ADR Draft 003: Data Storage Choice]]
- [[setup_guide|The "Get My Machine Ready" Guide]]
- [[start-here|Start Here]]
- [[tech-stack|Tech Stack]]
- [[the-setup-guide|The Setup Guide]]: Provide a stable note title that other raw docs can link to via `[[The Setup Guide]]`.
- [[welcome|👋 Hey there! Welcome to the team.]]

## Dependencies
- `/wiki` markdown pages
- `/raw` sources (immutable)

## Data Flow
1. Ingest reads `/raw` and writes/updates `/wiki` pages.
2. Update reconciles changed raw knowledge with existing `/wiki` pages.
3. Queries start from this index and drill into linked pages.

## Notes
- Last full ingest reflected here: 2026-04-26.

## Related Pages
- [[log]]
