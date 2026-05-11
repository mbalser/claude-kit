---
name: commit-changes
description: Use when authoring git commit messages. Verbose body required (what was implemented, design decisions, test coverage, Definition of Done result); subject ≤72 characters with a feat/fix/refactor/perf/test/docs/style/chore/revert prefix; body written for the future reader of `git log`.
when_to_use: When the user asks to commit, stage files, author a git message, or finalize a unit of work.
user-invocable: true
---

# Commit Changes

## Only invoke when explicitly asked

This skill describes how to write a commit message. It does not grant license to commit on its own. Only invoke when the user has explicitly asked to commit, stage, or finalize a unit of work — never proactively.

## Verbose commit messages are mandatory

The commit body must describe *what* was implemented, not just a one-line summary. Include:

- **New files/modules created and their purpose.**
- **Key design decisions** (e.g. protocols used, fallback behavior, integration points).
- **What tests cover** (number of tests, coverage result, key scenarios).
- **Definition of Done checklist results** (each gate from the project's DoD with pass/clean/coverage status; see the language skill for concrete gates and commands).

Write the body as if someone reading `git log` months later needs to understand the change without opening the diff.

## Subject line

- Use a prefix: `feat:`, `fix:`, `refactor:`, `perf:`, `test:`, `docs:`, `style:`, `chore:`, `revert:`.
- Subject line ≤ 72 characters; details go in the body.
- Imperative mood — "Add support for X", not "Added support for X".

## Prefix guide

- `feat:` — a wholly new feature.
- `fix:` — bug fix.
- `refactor:` — restructuring without behavior change.
- `perf:` — performance improvement.
- `test:` — test changes only (no production code change).
- `docs:` — documentation changes only.
- `style:` — formatting-only changes (no behavior change, no semantic change).
- `chore:` — anything outside the above (dependency bumps, CI/build/config edits, tool configuration).
- `revert:` — reverting a previous commit.

If the change includes both production code and tests for that code, use the production-code prefix (`feat:` / `fix:` / `refactor:` / `perf:`); the tests are part of the change, not a separate commit. `style:`, `chore:`, `docs:`, `test:`, and `revert:` are *not* production-code prefixes.

## Body structure

```
<prefix>: <subject ≤ 72 chars>

<one-paragraph summary of the change and why>

Implementation:
- <new module/file 1 and purpose>
- <new module/file 2 and purpose>
- <key design decision 1>

Tests:
- <number of new tests>, <coverage result>
- <key scenarios covered>

Definition of Done:
- <each gate from the project's DoD with pass/clean/coverage status — e.g. tests pass, type checker clean, linter clean, formatter clean, coverage N%; omit gates the project doesn't have>
```

## When the commit fails a pre-commit hook

If a pre-commit hook fails, the commit did *not* happen. Do not `--amend` (that would modify the previous commit, which may destroy work). Instead: fix the issue, re-stage, and create a **new** commit.

## `Co-Authored-By` trailer policy is per-project

This skill does not enforce a `Co-Authored-By` policy — append-or-not is a per-project decision. To suppress the global Claude Code default trailer in your project, add a `PostToolUse` hook on `git commit` (see `update-config`) or document the no-trailer policy in the project's CLAUDE.md.
