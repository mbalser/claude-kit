---
name: code-quality
description: Use when writing or reviewing code in any language (imperative or declarative). Universal block-level engineering principles — DRY, no dead code, small named units (≤30 lines), max nesting depth 2, single responsibility per unit, secrets via environment variables. Class-based and OOP-specific rules live in `oop-design` instead.
when_to_use: When writing or reviewing any code — functions, modules, configs, or scripts — regardless of language.
user-invocable: false
---

# Code Quality (Universal)

These rules apply to any language with a concept of a *named unit* (function, method, task, resource, view, role, module). The bundled language skills (`python`, `bash`, `go`, `ansible`, `terraform`) all use them; the rules generalize to any language not yet bundled.

The "unit" in each rule below means: whatever your language's smallest named, reusable block of code is.

## DRY — No code duplication

**Three similar lines is better than a premature abstraction.** Wait until the duplication is real before extracting, not in anticipation of it. If a "shared" helper has only one caller, it is not yet shared.

Once duplication is real: do not copy-paste a block and edit it; extract first, then call.

## No dead or unreachable code

- Do not write guard clauses, branches, or fallback returns that can never be triggered by any input.
- If a condition is structurally impossible, do not add a guard for it.
- Remove dead code when discovered rather than leaving it in place — but only within the scope of the change you were asked to make. If you notice unrelated pre-existing dead code while doing a narrow fix or feature, surface it for the user rather than silently deleting it (see `surgical-edits`).

## Small named units — ≤ 30 non-blank lines

If a unit (function, method, Ansible task list, Terraform resource block) exceeds 30 non-blank lines, it is doing more than one thing. Extract sequential phases into named sub-units. The orchestrating unit should read as a table of contents: dispatch, delegate, return.

## Max nesting depth: 2

Inside a unit, two levels of nesting is fine; three is a smell.
- `for > if` — fine.
- `for > for > if > if` (depth 4) — extract the inner loop or condition into a named helper.

Deep nesting hides intent.

## Single responsibility per unit

Every unit has exactly one reason to change. The litmus test: *can you describe the unit's purpose in a single sentence without "and"?*

This rule applies whatever the unit is:
- A Python class → one responsibility (see `oop-design` for the class-specific elaboration).
- An Ansible role → one responsibility (one thing the role makes true on a host).
- A Terraform module → one responsibility (one logical resource grouping).
- A SQL view → one responsibility (one query result the consumer needs).

## Keep pure logic free of side effects

A function is *pure* when its output depends only on its inputs and it has no observable effect on the world. Pure functions are easy to test, easy to compose, and easy to reason about. Impure operations are unavoidable at the boundaries — but they must stay at the boundaries, not be mixed into computation.

A **side effect** includes any of:

- **I/O** — disk, network, stdout/stderr, database calls, message-queue sends.
- **Shared state mutation** — writing to globals, module-level mutables, fields not owned by the function, or arguments passed in (mutating a caller's list/dict).
- **Time-dependent reads** — `datetime.now()`, `time.time()`, system clocks. Inject a clock if the value matters.
- **Randomness** — `random.*`, UUID generation, anything that returns different output on identical input. Inject the source if needed.
- **Logging** — technically I/O; often slipped into pure functions to "trace what happened". Move it out or pass a logger explicitly.
- **Exception-as-control-flow** — raising to signal a non-exceptional branch. Return a value (`Result`, `Optional`, tagged enum) instead.

The discipline: separate the *what* (pure transformation) from the *how it touches the world* (the impure call site). A pure function returns the result; a separate caller takes that result and performs the side effect.

```
# wrong — mixed: compute, write to DB, and log all in one unit
function process_order(order):
    total = sum(item.price for item in order.items) * (1 + TAX_RATE)
    db.execute("UPDATE orders SET total=? WHERE id=?", total, order.id)
    log.info("processed order", order.id, total)

# correct — split: pure compute, separate impure boundary
function order_total(order) -> number:                           # pure
    return sum(item.price for item in order.items) * (1 + TAX_RATE)

function persist_order_total(order_id, total):                   # impure boundary
    db.execute("UPDATE orders SET total=? WHERE id=?", total, order_id)
    log.info("persisted order", order_id, total)
```

## Secrets via environment variables only

Never hardcode credentials, API keys, tokens, or other secrets. Read them from environment variables (or a secrets manager wired through environment variables). This applies in every language.

## Prefer declarative over imperative where the language supports both

Where a language offers both styles (e.g. SQL `JOIN` vs. cursor loop, Terraform `for_each` vs. count+conditional, Ansible `loop` vs. shell `for`), use the declarative form. Declarative code is easier to read, easier to refactor, and easier for tools to analyze.
