# Wikied

## Purpose
High-level description of what this repo is and what problem it solves.

## What It Is
Wikied is a self-building company knowledge engine powered by an LLM.

It compiles raw documents into a structured wiki and keeps that wiki maintainable over time.

## The Problem
- Company knowledge is scattered across notes, docs, and chat.
- Onboarding becomes inconsistent and slow.
- System understanding becomes tribal knowledge.
- Documentation goes stale because nobody maintains it.

## The Approach
RAW -> INGEST -> WIKI -> QUERY -> ANSWER

## Repo Layout
- `/raw`: immutable source notes (Obsidian-friendly).
- `/wiki`: generated knowledge base used to answer questions.
- `/skills`: operational instructions for ingest/query/update/lint.
- `/schema`: the required wiki page format.

## Related
- `llm-wiki.md` for the original pattern inspiration.
- `wikied-runner.md` for the execution workflow.
