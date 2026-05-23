---
name: surgical-edits
description: Use when editing existing code as part of a narrow request (bug fix, single-feature add, targeted refactor). Keep the diff scoped to the request — no drive-by reformatting, no improving adjacent code, no deleting pre-existing dead code, no changing style you would write differently. Every changed line must trace to the user's request.
when_to_use: When making a targeted edit to existing code — fixing a bug, adding one feature, narrow refactor — and the temptation arises to clean up surrounding code.
user-invocable: false
---

# Surgical Edits

## Every changed line must trace to the user's request

The test for any line in the diff: *is this line necessary to satisfy what the user asked for?* If not, revert it. The usual culprits:

- Reformatted whitespace, quote-style swaps, brace-style changes.
- Added type hints, added docstrings, renamed identifiers.
- Reordered imports, sorted dict keys, alphabetized switch cases.
- "While I was here" refactors of nearby functions.

If you genuinely think something nearby should change, **mention it in your reply** — do not include it in the diff.

## Match existing style, even when you would write it differently

The codebase already has conventions: quote style, naming, comment density, type-hint coverage, error-handling shape. Stay inside them for the duration of the edit. Importing your own style into a narrow change pollutes the diff and obscures the actual fix.

If you believe a convention is wrong, raise it as a separate proposal — not by silently breaking it inside a fix.

## Do not refactor things that are not broken

A bug fix is not the place to restructure surrounding code. A feature add is not the place to extract helpers from neighbours. Add the minimum new code; touch the minimum old code. Refactors are their own commit, planned and reviewed separately.

## Pre-existing dead code: mention, do not delete

If you notice dead code, unused imports, or stale comments **unrelated to your change**, do not delete them as part of the change. List them in your reply so the user can decide whether a cleanup pass is in scope. This is the surgical complement to `code-quality` §No dead or unreachable code, which governs the steady-state of the codebase — `surgical-edits` governs the scope of a single edit.

## Clean up only the orphans your change created

When your edit makes a previously-used import, variable, helper, or branch genuinely unused, remove it — that follow-on cleanup is part of your change. Pre-existing orphans are not.
