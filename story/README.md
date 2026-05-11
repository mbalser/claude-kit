# Story

The "why" behind this kit. Ten recurring patterns drawn from a real project's experience evolving Claude rules — first as a single `CLAUDE.md`, then as a directory of focused skills. Every chapter is a fix for a problem that actually happened.

| File | Role |
|---|---|
| `STORY.md` | Ten thematic chapters. Each chapter has the same shape: a one-line **pattern**, a description of **what goes wrong** without it, **what works** instead, and **how to recognize** the pattern in your own project. |

## When to read it

Two reading modes:

- **Linear, before you start.** Read end-to-end (~25 minutes) to understand the design philosophy of the rest of the kit. The directory layout (`.claude/CLAUDE.md` index, `.claude/skills/`, `plan/`, `tools/`) and several plan phases are direct expressions of these patterns.
- **As reference, when something hurts.** When a skill is failing — the agent ignores it, applies it where it shouldn't, or burns turns asking what to do — open `STORY.md` and scan the chapter titles. Your failure mode is probably already named.

## Chapter index

| # | Title | The pattern |
|---|---|---|
| 1 | Rules are a record of pain, not an aspiration | Encode pain you've felt; not pain you predict. |
| 2 | Scope: skills are HOW, not WHAT | Working rules go in skills; project knowledge lives in architecture docs. |
| 3 | The thin-index pattern | Thin `CLAUDE.md` (user- or project-level) lists skills; rules live in skills. |
| 4 | Token economy | Always-on lines cost context every session. Compress, lazy-load (skills), then index. |
| 5 | Auto-stage generated docs | A pre-commit hook regenerates and stages, every time. |
| 6 | External rule ingestion with explicit precedence | One-line conflict-resolution rule beats per-rule arbitration. |
| 7 | Write for the literal reader | Aspirational verbs and unitless numbers fail under literal interpretation. |
| 8 | Reality-filter directives belong in their own skill | Anti-hallucination rules are portable; keep them separate. |
| 9 | Environment lessons count | OS- and platform-level gotchas belong in a dedicated environment skill. |
| 10 | Decompose by task; bundle by language | Cross-cutting concerns split per task; language specifics bundled per language. |

## How this directory relates to the rest of the kit

`STORY.md` does not produce any artifact in your project — nothing here ships into your repo. It is the rationale the rest of the kit is built on:

- The skills layout (`.claude/CLAUDE.md` index + `.claude/skills/` with auxiliary data files co-located inside each skill) implements chapters 3, 4, 8, and 10.
- The `tools/` scripts (context generator + pre-commit hook + SAST scraper) implement chapters 4, 5, and 6.
- The plan in `plan/create-claude-md-plan.md` is structured around chapters 1, 2, 4, 7, and 9 — discovery before rules, scope discipline, compression, literal-reader pass, environment lessons.

If a future chapter emerges in your own project (an eleventh pattern you keep hitting), add it. The story is meant to grow.
