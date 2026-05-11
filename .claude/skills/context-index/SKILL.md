---
name: context-index
description: Use when this project has multiple long source documents (architecture notes, glossary, research) you want Claude to reference efficiently across sessions. Configure tools/generate_context.py, install the pre-commit hook that auto-regenerates CONTEXT.md, resolve --check warnings.
when_to_use: When the project has multiple long source documents to compress into a single CONTEXT.md parsing index, or when `/context-index` is invoked.
user-invocable: true
---

# Generated Context Index

## Prerequisites check (do this first)

Before doing anything else, verify the tooling is present in the current project:

```bash
test -f tools/generate_context.py && test -f tools/pre-commit && echo OK || echo MISSING
```

If the check prints `MISSING` (or fails), do **not** proceed. Tell the user:

> The `tools/generate_context.py` script and the `tools/pre-commit` hook are not in this project. Copy them from the claude-kit repo (`tools/generate_context.py`, `tools/pre-commit`) into this project's `tools/` directory, then re-invoke `/context-index`.

Only continue past this section once the tooling is in place.

---

> **This skill describes optional project-level tooling.** It is **not self-contained at user level** — the scripts it references (`tools/generate_context.py`, `tools/pre-commit`) are not bundled with the skill and are not auto-installed by a user-level skill copy. To use this workflow in a project, you must copy the kit's `tools/` directory into that project (or onto your `$PATH`) and configure it per the instructions below. The skill exists at user level only as a reference for how to set the workflow up; it does not provide the tooling itself.

If your project has multiple long source documents (architecture, research notes, glossary) that you want Claude to reference efficiently across sessions, use `tools/generate_context.py` to compress them into a single `CONTEXT.md` parsing index.

**Never edit the generated `CONTEXT.md` manually — always regenerate via the script.**

## Files

| File | Role |
|---|---|
| `tools/generate_context.py` | Parses your source docs, generates `CONTEXT.md` |
| `CONTEXT.md` (or wherever you point the output) | Auto-generated — read-only, give to Claude as the first document |
| `tools/pre-commit` | Git hook: regenerates `CONTEXT.md` when source files are staged |

## Commands

```bash
python tools/generate_context.py --source-dir docs               # regenerate CONTEXT.md
python tools/generate_context.py --source-dir docs --check       # validate only (exit 0=ok, 1=warnings, 2=errors)
python tools/generate_context.py --source-dir docs --auto-stage  # regenerate + git add CONTEXT.md
```

## Pre-commit hook installation

```bash
cp tools/pre-commit .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
```

The hook detects staged source files, runs `--check`, regenerates `CONTEXT.md`, and auto-stages it. Blocks commit on errors, warns on warnings.

## When `--check` reports warnings

| Warning | Fix in `tools/generate_context.py` |
|---|---|
| New `.md` file not in `SOURCE_FILES` | Add an entry to the `SOURCE_FILES` list |
| Concept without location | Fix search term in `key_terms` inside `build_concept_index()` |
| No parameters extracted | Check `PARAM_TABLE_RE` regex (requires backtick-wrapped names) |
| Architecture changed (new layer/component/dataflow) | Update the architecture summary code block inside `generate_context()` manually |

## Design principles

- The `CONTEXT.md` output and any working rules (skills, etc.) are excluded from source-file discovery (they are not source docs themselves).
- The generator must be robust against incremental doc changes.
- Only add new extractors if they serve the concept index or architecture overview.
