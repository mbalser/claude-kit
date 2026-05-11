---
name: context-index
description: Use when this project has multiple long source documents (architecture notes, glossary, research) you want Claude to reference efficiently across sessions. Bundles a generator and a pre-commit hook that auto-regenerate CONTEXT.md.
when_to_use: When the project has multiple long source documents to compress into a single CONTEXT.md parsing index, or when `/context-index` is invoked.
user-invocable: true
---

# Generated Context Index

This skill is self-contained. The generator and the pre-commit hook ship inside `${CLAUDE_SKILL_DIR}/scripts/` (the variable resolves to the skill's install path — typically `.claude/skills/context-index/` in this kit).

If your project has multiple long source documents (architecture, research notes, glossary) that you want Claude to reference efficiently across sessions, use the bundled generator to compress them into a single `CONTEXT.md` parsing index.

**Never edit the generated `CONTEXT.md` manually — always regenerate via the script.**

## Files

| File | Role |
|---|---|
| `${CLAUDE_SKILL_DIR}/scripts/generate_context.py` | Parses your source docs, generates `CONTEXT.md` |
| `${CLAUDE_SKILL_DIR}/scripts/pre-commit` | Git hook: regenerates `CONTEXT.md` when source files are staged |
| `CONTEXT.md` (or wherever you point the output) | Auto-generated — read-only, give to Claude as the first document |

## Setup

1. Edit `${CLAUDE_SKILL_DIR}/scripts/generate_context.py` to configure your project (search for `CONFIGURE-HERE:`): fill in `SOURCE_FILES`, `key_terms`, `skip_names`, `CROSS_REF_RE`, and the architecture summary block.
2. Edit `${CLAUDE_SKILL_DIR}/scripts/pre-commit`: replace `SOURCE_FILES=""` with the same paths as step 1 (space-separated).
3. Install the hook. Two options:
   - **Context-index only**: `cp .claude/skills/context-index/scripts/pre-commit .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit`
   - **Kit composite (validator + context-index)** *(recommended for kit users)*: `cp tools/pre-commit .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit`

## Commands

```bash
python ${CLAUDE_SKILL_DIR}/scripts/generate_context.py --source-dir docs               # regenerate CONTEXT.md
python ${CLAUDE_SKILL_DIR}/scripts/generate_context.py --source-dir docs --check       # validate only (exit 0=ok, 1=warnings, 2=errors)
python ${CLAUDE_SKILL_DIR}/scripts/generate_context.py --source-dir docs --auto-stage  # regenerate + git add CONTEXT.md
```

## When `--check` reports warnings

| Warning | Fix in `generate_context.py` |
|---|---|
| New `.md` file not in `SOURCE_FILES` | Add an entry to the `SOURCE_FILES` list |
| Concept without location | Fix search term in `key_terms` inside `build_concept_index()` |
| No parameters extracted | Check `PARAM_TABLE_RE` regex (requires backtick-wrapped names) |
| Architecture changed (new layer/component/dataflow) | Update the architecture summary code block inside `generate_context()` manually |

## Design principles

- The `CONTEXT.md` output and any working rules (skills, etc.) are excluded from source-file discovery (they are not source docs themselves).
- The generator must be robust against incremental doc changes.
- Only add new extractors if they serve the concept index or architecture overview.
