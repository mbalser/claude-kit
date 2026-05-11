---
name: plan-feature
description: Use when planning a new component or laying out the work for a feature. Covers the skeleton-first scaffold, one-component-per-session execution, the language-agnostic Definition of Done checklist, post-implementation reviewer dispatch, and subagent model selection.
when_to_use: When the user asks to design, plan, scaffold, or break down a new feature or component.
user-invocable: true
---

# Plan a Feature

## Subagent model selection

For subagent-dispatched work, use the latest Opus with the 1M context window. Select at session start with `/model opus[1m]` — the alias resolves to whichever Opus version is current, so the instruction does not need updating when a new Opus ships. Subagents inherit the session's model, so no per-dispatch `model` override is needed.

---

## Phase 1 — Skeleton first

**Scope:** Phase 1 applies only when introducing a brand-new top-level component (new subpackage). Do not re-scaffold modules that already exist.

Before writing any real logic in a new component, scaffold its complete package structure with stubs:
- All modules present with correct imports and module-level public-API declaration (e.g. `__all__` in Python).
- All classes/functions defined with correct signatures and a not-implemented sentinel (e.g. `raise NotImplementedError` in Python).
- Build manifest with all planned dependencies declared (e.g. `pyproject.toml`, `package.json`, `go.mod`).
- Test directory mirroring the source layout (empty test files).
- The skeleton must be importable and pass the type checker cleanly.

---

## Phase 2 — One component per session

Implement components in dependency order. Each component is a single session's work; do not multitask across components in one session.

### Definition of Done for each component (language-agnostic)

- Component fully implemented (no not-implemented sentinels remaining).
- All `/test-discipline` requirements met for the component (happy + error pair, boundary-value coverage, 100% line coverage, all tiers passing).
- Type checker passes with zero errors.
- Linter passes with zero errors.
- Formatter check passes with zero diffs.
- No unrelated components modified. Minimal, justified changes to shared types are permitted when the new component requires them; the commit body must list these explicitly (see `/commit-changes`).

For the concrete commands per language, see the language skill (`/python`, `/bash`, `/go`, `/ansible`, `/terraform`).

### Post-implementation reviews (mandatory after each finished component)

- Dispatch a code-reviewer subagent for a **spec compliance review** — pass the plan/spec in the prompt; the agent verifies the implementation matches spec/plan requirements, flags deviations, and fixes any issues found.
- Dispatch a code-reviewer subagent for a **code quality review** — pass the relevant skills as context (`/code-quality`, `/architecture-invariants`, `/test-discipline`, the language skill, and any SAST reference); the agent checks adherence and fixes any issues found.
