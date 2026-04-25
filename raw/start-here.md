---
alias: [Start Here, Home, Nexus Brain]
tags: [onboarding, index]
---

# Start Here

## What this is
This `raw/` folder is an Obsidian-style vault of source documents.

These files are the source of truth and are treated as immutable inputs for the generated wiki in `/wiki`.

## Where to begin
- New to the team: [[Welcome]]
- Set up your machine: [[The Setup Guide]]
- Learn how the team works: [[How we work]]
- Understand the platform stack: [[Our Tech Stack]]
- See what's next: [[Product Roadmap: Q2 & Q3 2026]]

## Notes
- Wikilinks like `[[Welcome]]` resolve by note title (and aliases), not just filename.
- If a link looks broken, add an `alias:` to the target note to match the link text.
- This vault also contains synthetic scale notes under `raw/samples/` used to test ingestion and querying at higher volume.
- The LLM should treat `raw/samples/` exactly like any other raw source: immutable input that can be summarized into `/wiki`.
