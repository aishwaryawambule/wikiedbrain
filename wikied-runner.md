# Wikied Runner

## Purpose
Define the execution workflow for the wiki engine: what commands exist, what they read/write, and what guarantees they must maintain.

This file is about "how to run" the system. It should not duplicate the wiki page schema or the system brain.

## Inputs and Outputs
- Inputs: `/raw` markdown (immutable)
- Outputs: `/wiki` markdown (LLM-generated and maintained)
- Invariants:
  - `/raw` is never modified
  - `/wiki` pages follow `schema/wiki-schema.md`
  - query answers are grounded in `/wiki` only

## CLI
Use the local CLI:
- `./wikiedbrain models`
- `./wikiedbrain ingest [raw/path.md ...]`
- `./wikiedbrain query "your question"`
- `./wikiedbrain lint`

The CLI uses a local Ollama server (default `http://localhost:11434`).
Select the model with `--model ...` (or `OLLAMA_MODEL`).

## Mode: Ingest
Goal: convert raw documents into schema-compliant wiki pages and keep the wiki coherent.

Steps:
1. Read one raw document.
2. Extract stable entities, concepts, and workflows present in that document.
3. Create or update wiki pages in `/wiki` (avoid duplication).
4. Add or repair cross-links.
5. Update `wiki/index.md` (navigation) and `wiki/log.md` (chronology) when meaningful.

## Mode: Query
Goal: answer a question using only `/wiki`.

Steps:
1. Select relevant wiki pages (start from `wiki/index.md`).
2. Synthesize an answer grounded in the selected pages.
3. Include references to the wiki files used.
4. If missing, respond: "Not available in wiki."

## Mode: Update
Goal: reconcile new or changed raw knowledge with existing wiki pages.

Steps:
1. Identify what changed in the inputs.
2. Merge without losing important knowledge.
3. Resolve inconsistencies and duplication across wiki pages.
4. Maintain schema and links.

## Related
- `claude.md` for non-negotiable rules.
- `skills/*.md` for per-mode operational constraints.
- `schema/wiki-schema.md` for the required page structure.
