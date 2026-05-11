# Plan

A staged plan for **project-level customization** of skills, written to be handed straight to a Claude session.

> **First, install the kit user-level.** Most usage of this kit is `cp -r .claude/* ~/.claude/` — see the repo README. This plan covers what comes *after*: building project-specific skill overrides when one project needs different rules than your user-level baseline.

| File | Role |
|---|---|
| `create-claude-md-plan.md` | 8-phase staged plan: discovery → project `.claude/` skeleton → architecture invariants → tune override language bundles → SAST (optional) → context generator (optional) → literal-reader pass → environment lessons. Each phase has a goal, steps, a deliverable, and a verification command. |

## When to use this plan

- You have already installed the kit at `~/.claude/` (the user-level baseline).
- A specific project needs *different* rules: different architecture invariants, a different toolchain, project-specific SAST, etc.
- You want a structured way to build those project-level overrides.

If you only need the user-level baseline, you do not need this plan — the README's `cp -r .claude/* ~/.claude/` install is enough.

## How to use it

Two modes, pick one:

1. **Hand it to Claude.** Open a Claude Code session in your target project and say:

   > Please execute the plan at `<path-to-this-kit>/plan/create-claude-md-plan.md` one phase at a time. After each phase, post a status update and pause for me to confirm before continuing.

   The plan is written for this mode — Claude works through one phase, posts a deliverable, runs the verification command, and waits.

2. **Walk it yourself.** Read the plan top to bottom. Each phase has the rationale inline; you can do the work manually if you prefer to retain full control over what lands in your project.

## Before you start

Set the kit path so the plan's copy commands resolve:

```bash
export EXPORT_DIR="<path-to-this-kit>"
```

The plan assumes you have cloned this kit somewhere accessible from your project's working directory, and that you have already done the user-level install (`cp -r .claude/* ~/.claude/`).

## What you get when the plan is done

After Phase 8 your project has:

- `<project>/.claude/CLAUDE.md` (optional) — project-specific notes, concatenated with the user-level index.
- `<project>/.claude/skills/<name>/SKILL.md` — project-level override skills, overriding the user-level baseline for the specific skills you customized (typically `architecture-invariants`, possibly a language bundle).
- The user-level baseline continues to supply everything else.
- An environment skill (project- or user-level) with at least one recorded lesson.
- Optionally: a SAST rules reference shipped inside the language skill (e.g. `<project>/.claude/skills/python/python-sast.md`) and a context-generator + pre-commit hook in `<project>/tools/`.

## Phases at a glance

| # | Phase | Required? |
|---|---|---|
| 1 | Discovery — inventory languages, tools, environment quirks | yes |
| 2 | Skeleton — project `.claude/` with only the skills that need overriding | yes |
| 3 | Architecture invariants — 5–10 hard constraints | yes |
| 4 | Tune the override language bundles to your project's toolchain | only if a language bundle differs from your user-level baseline |
| 5 | External rule ingestion (e.g. SAST) | optional |
| 6 | Generated-doc tooling (`CONTEXT.md` + pre-commit hook) | optional |
| 7 | Literal-reader strictness pass — resolve every ambiguity | yes |
| 8 | Environment lessons — ongoing | yes (ongoing) |

Phases 5 and 6 are optional and clearly marked as such in the plan; skip them if you do not need vendor SAST or a `CONTEXT.md` index.

## Why the plan exists

Project-level overrides written ad-hoc tend to either duplicate user-level rules (wasting context tokens) or under-specify the project's actual constraints. The plan forces the work into a sequence — discovery before authoring, skeleton before content, literal-reader pass before "done" — so the output is grounded in what actually differs from your user-level baseline. See `story/STORY.md` chapters 1, 4, and 7 for the patterns that motivated the phase order.
