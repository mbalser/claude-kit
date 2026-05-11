---
name: plan-feature
description: Use when planning a new component or laying out the work for a feature. Covers the language-agnostic Definition of Done checklist, post-implementation reviewer and test-writer dispatch, and subagent model selection.
when_to_use: When the user asks to design, plan, or break down a new feature or component.
user-invocable: true
---

# Plan a Feature

## Subagent model selection

For subagent-dispatched work, use the latest Opus with the 1M context window. Select at session start with `/model opus[1m]` — the alias resolves to whichever Opus version is current, so the instruction does not need updating when a new Opus ships. Subagents inherit the session's model unless they pin their own `model:` field, so no per-dispatch `model` override is needed.

---

## Definition of Done for each component (language-agnostic)

A **component** is a self-contained unit of work — typically a module, subpackage, or feature implementation that can be reviewed and tested independently.

- Component fully implemented (no scaffolding sentinels remaining).
- All `test-discipline` requirements met for the component (happy + error pair, boundary-value coverage, 100% line coverage, all tiers passing).
- Type checker passes with zero errors.
- Linter passes with zero errors.
- Formatter check passes with zero diffs.
- No unrelated components modified. Minimal, justified changes to shared types are permitted when the new component requires them; the commit body must list these explicitly (see `/commit-changes`).

For the concrete commands per language, see the language skill (`python`, `bash`, `go`, `ansible`, `terraform`).

## Post-implementation reviews (mandatory after each finished component)

- Dispatch the `code-reviewer` subagent for a **spec compliance review** — pass the plan/spec in the prompt; the agent verifies the implementation matches spec/plan requirements, flags deviations, and fixes any issues found.
- Dispatch the `code-reviewer` subagent for a **code quality review** — pass the relevant skills as context (`code-quality`, `test-discipline`, the language skill — including its Architecture Invariants section if it has one — and any SAST reference); the agent checks adherence and fixes any issues found.
- Dispatch the `test-writer` subagent if any unit lacks the required happy + error/edge pair, or if coverage is below the project target.
