# wikiedbrain

Local-first **LLM Wiki** engine: it incrementally compiles immutable `/raw` documents into a maintained, queryable `/wiki` (Markdown) knowledge base.

This repo follows the [llm-wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) pattern by [Andrej Karpathy](https://gist.github.com/karpathy): instead of doing “RAG over raw docs” on every question, the LLM keeps a persistent wiki up to date (pages, cross-links, index, log), and queries are answered from the wiki layer only.

## What this repo does

`wikiedbrain` acts as a compiler for your knowledge. It takes unstructured markdown files (e.g., from an Obsidian vault or a `raw/` directory) and uses an LLM to synthesize them into a structured, interlinked wiki. 

Key features:
- **Incremental Compilation**: Only processes new or updated raw files.
- **Persistent State**: Maintains a `wiki/index.md` for navigation and a `wiki/log.md` for chronology.
- **Grounded QA**: The `query` command answers questions using *only* the generated wiki, preventing hallucinations from the model's base training data.
- **Link Integrity**: Automatically repairs and maintains wikilinks between pages.

## Why I created this repo

I created this project to address the common "Context Window" and "Hallucination" problems in traditional RAG (Retrieval-Augmented Generation) systems. 

- **Local-First & Private**: By using local LLMs (via Ollama), your data never leaves your machine.
- **Structured Knowledge**: Traditional RAG often retrieves disconnected snippets. This engine forces the model to *synthesize* knowledge into durable pages, leading to higher-quality answers.
- **Stable References**: Instead of a "black box" vector database, you have a human-readable Markdown wiki that you can browse in Obsidian or any text editor.

## Custom Model Integration

This engine is designed to work seamlessly with custom local models via **Ollama**.

- **Skills-Based Prompting**: Prompting logic is split into "Skills" (`skills/*.md`) and a core "Brain" (`claude.md`). This allows you to swap out specific behaviors (like how it ingests vs. how it queries) without changing the core engine.
- **Small Model Optimized**: It includes robust JSON-ish parsing in `wikied/jsonutil.py` to handle cases where smaller models (like `gemma2:2b` or `phi3`) might fail to produce perfectly escaped JSON.
- **Schema Enforcement**: Every page written by the model is normalized against `schema/wiki-schema.md` to ensure a consistent structure across the entire knowledge base.

## CLI Integration

`wikiedbrain` provides a simple, unified interface for managing your wiki:

```sh
./wikiedbrain models                 # List available Ollama models
./wikiedbrain ingest                 # Ingest all raw/**/*.md (excluding raw/.obsidian)
./wikiedbrain ingest raw/foo.md      # Ingest a specific raw file
./wikiedbrain update                 # Reconcile all raw files against the current wiki
./wikiedbrain update raw/foo.md      # Reconcile a specific raw file
./wikiedbrain query "your question"  # Answer using ONLY /wiki pages
./wikiedbrain lint --fix             # Repair links / create missing stub pages locally
```

**Configuration Options:**

- `--ollama-url ...` (or `OLLAMA_URL`, default `http://localhost:11434`)
- `--model ...` (or `OLLAMA_MODEL`, default `gemma2:2b`)
- `--raw-dir ...` (default `raw`)
- `--wiki-dir ...` (default `wiki`)


## Mental Model

- `/raw` is the immutable source layer (Obsidian vault style notes). This is where you place your actual documents.
- The model compiles those sources into `/wiki` pages (summaries, concepts, entities, runbooks, ADRs, etc).
- Queries are answered from `/wiki` only.
- The engine keeps navigation up to date via `wiki/index.md` and chronology via `wiki/log.md`.

## Repo Layout

Top-level:

- `raw/`: immutable inputs. The engine never edits files under `raw/`.
  > [!NOTE]
  > The sample files currently in `raw/` are provided for testing and learning purposes. End users should put their own actual documents here to build their personalized wiki knowledge base.
- `wiki/`: generated/maintained wiki pages.
  - `wiki/index.md`: canonical navigation page (auto-generated).
  - `wiki/log.md`: append-only chronology (auto-generated).
  - Other wiki pages may be generated locally, but the default `.gitignore` ignores them so the repo stays small.
- `schema/wiki-schema.md`: minimal schema for wiki pages (dynamic structure; only a few required invariants).
- `claude.md`: “brain” (non-negotiable grounding rules).
- `skills/`: small prompt fragments for each operational mode.
- `wikied/`: Python implementation.
- `wikied_cli.py`: argparse CLI entrypoint.
- `wikiedbrain`: repo-local launcher script (`./wikiedbrain ...`).
- `tools/`: helper scripts (e.g. generating synthetic raw samples).
- `llm-wiki.md`: reference doc describing the original llm-wiki pattern.
- `wikied.md`, `wikied-runner.md`: repo docs describing purpose and workflow.

## How `index.md` Is Used

There are two different `index.md` files:

- `index.md` (repo root): optional lightweight entrypoint if you want one (not required by the engine).
- `wiki/index.md`: the canonical navigation map for the generated wiki. It is auto-created and auto-maintained as a catalog of wiki pages.

In the current CLI implementation:

- `wikied query` always includes `wiki/index.md` when present, and includes `wiki/log.md` when the question looks timeline/recency-related.
- `wikied ingest` and `wikied update` ensure `wiki/index.md` and `wiki/log.md` exist and keep them up to date (index rebuilt; log entries appended).

## Wiki Generation Contract (Model Output)

Both `ingest` and `update` ask the model to output a JSON object shaped as:

```json
{
  "writes": [
    {
      "filename": "some_page.md",
      "markdown": "# Title\n\n...full markdown..."
    }
  ]
}
```

Notes:

- The engine ignores model attempts to write `index.md`/`log.md` (engine-maintained).
- The engine is tolerant of common “JSON-ish” model output failures (code fences, literal newlines inside strings, unescaped quotes in markdown) via `wikied/jsonutil.py`.
- The engine normalizes every written page to the schema invariants:
  - If the model forgot the H1 title, the engine injects one derived from the filename.
  - If the model forgot `## Related Pages`, the engine appends it.

## Obsidian Link Guarantees

After `ingest` and `update`, the engine runs a post-pass that:

- Rewrites `[[Title]]` into `[[note_id|Title]]` when it can resolve the target uniquely via wiki titles/aliases.
- Avoids rewriting inside fenced code blocks.
- Ensures each page has a `## Related Pages` section and adds outgoing links there.

This behavior lives in `wikied/linkfix.py` and `wikied/linkutil.py`.

## `lint --fix` Behavior (No Broken Links)

`./wikiedbrain lint --fix` is intentionally local-only (no model calls). It can:

- Run the link rewrite pass and rebuild the index.
- Create missing target pages for unresolved wikilinks as small placeholder pages (so Obsidian has no broken links).
- Upgrade tiny placeholder pages with `## Purpose`/`## Notes` and add backlinks when it can infer them.

It cannot invent real content for missing concepts; for that you ingest/update with the model.

## `source_raw` Mapping (Update Reliability)

Every wiki page written by `ingest`/`update` is stamped with frontmatter:

```yaml
---
source_raw: raw/some-file.md
---
```

`update` uses `source_raw` to strongly prefer updating the existing wiki pages that were previously derived from a given raw document.

## Codebase Guide (`wikied/`)

- `wikied/app.py`: wires argparse args to subcommands.
- `wikied/ollama.py`: minimal Ollama HTTP client (`chat()`), error wrapping.
- `wikied/prompt_loader.py`: loads `claude.md`, `schema/wiki-schema.md`, `skills/*.md` and builds chat messages.
- `wikied/ingest.py`: ingest pipeline (raw -> model writes[] -> schema normalize -> `source_raw` stamp -> link-fix -> index rebuild -> log entry).
- `wikied/update.py`: update pipeline (select relevant wiki bundle -> model writes[] -> apply safe writes -> link-fix -> index rebuild -> log entry).
- `wikied/query.py`: query pipeline (select relevant wiki pages starting from index/log -> model answer grounded in wiki).
- `wikied/wikiio.py`: filesystem IO helpers, schema checks/normalization, index rebuild, log append.
- `wikied/jsonutil.py`: robust parsing for “JSON-ish” model outputs.
- `wikied/linkutil.py`: Obsidian-ish wikilink parsing + normalization helpers.
- `wikied/linkfix.py`: post-pass that rewrites links and ensures `## Related Pages`.
- `wikied/frontmatter.py`: non-destructive `source_raw` insertion/update.
- `wikied/lint.py`: local lint + fix routines (broken links, missing required sections).
- `wikied/models.py`: lists available Ollama models.

## Troubleshooting

- If you see `Operation not permitted` reaching Ollama, the command is being run in a sandboxed environment that blocks localhost networking. Run it with the necessary permissions in your environment.
- If the model keeps writing `index.md`/`log.md` only during `update`, the engine will ignore those writes and retry requiring at least one real wiki page update.
