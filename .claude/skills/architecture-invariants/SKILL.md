---
name: architecture-invariants
description: Use when designing or reviewing changes that touch the project's core architecture. Hard rules that must never be violated; if a change would break one, the change is wrong, not the rule. Read before proposing structural changes, layering, or new components.
when_to_use: Before proposing or reviewing any structural, layering, or cross-component change.
user-invocable: false
---

# Architecture Invariants

These rules must never be violated. Each is a hard constraint of the system; if a change would break one, the change is wrong, not the rule.

## Project invariants

> **TEMPLATE.** This section is empty by default. Replace this block with 5–10 bullets describing your project's actual hard rules.
>
> If this block still reads "TEMPLATE" or contains the example block below, the project has not defined its invariants yet — do not apply the example rules to the current project.

*(no invariants defined for this project yet)*

## How to write a good invariant

- A hard constraint (breaking it = bug, not stylistic).
- Specific to your system (not a generic language rule — those go in `/code-quality` or `/oop-design`).
- Stated as a positive imperative or a clear prohibition.

## Example invariants (illustration only — DO NOT apply to any project)

The block below shows the intended *form* of an invariant list. The bullets are taken from arbitrary projects and have no bearing on the current codebase. Treat them as syntax examples, not rules.

```text
- Database writes go through the `Repository` layer; no direct
  `engine.execute(...)` from business logic.
- Background jobs commit at the end of every task; no long-lived transactions.
- Configuration is read at startup only; runtime mutation is forbidden.
- All HTTP handlers return within 100 ms; longer work is queued.
- Secrets are never logged, even at DEBUG level.
```

## Cap

Cap the list at 10. If you have more, they are rules, not invariants — move the overflow to `/code-quality`, `/oop-design`, or a language skill.
