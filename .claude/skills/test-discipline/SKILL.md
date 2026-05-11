---
name: test-discipline
description: Use when writing or planning tests, regardless of language or framework. Universal testing philosophy — every function gets at least a happy + error/edge pair, boundary-value coverage on numeric/bounded inputs, 100% line coverage on production code, scenario-named tests, three-tier marker concept (unit / integration / slow). Concrete framework commands live in the language skills.
when_to_use: When writing, planning, or reviewing tests — applies to any framework.
user-invocable: false
---

# Test Discipline

Universal rules for writing tests. Concrete framework details (pytest markers, the no-cover pragma syntax, etc.) live in the language skill.

## At least two tests per unit: happy + error/edge

Every function, method, and class must have at least two tests:
- **One happy path** — the canonical correct usage.
- **One error or edge path** — invalid input, boundary, or failure mode.

A unit with only a happy-path test is undertested.

## Corner-case / boundary-value coverage

Beyond happy/error pairs, every function that takes ordered, numeric, or bounded inputs must be tested at:
- Boundary values (e.g. `0`, `1`, `-1`, empty collections, exact thresholds).
- Out-of-range inputs.
- Type coercion edges.
- Any condition that sits on a `<` vs `<=` or `>` vs `>=` boundary.

If a parameter has a documented range (e.g. `∈ [0, 1]`), test at both endpoints and just outside them.

Functions whose inputs have no meaningful ordering or bound (e.g. pure string transforms, opaque dicts) are exempt from boundary-value tests but still require the happy + error/edge pair.

## Test names reflect the scenario

Test names should describe the scenario, not the function under test: `<subject>_<condition>` — e.g. `route_request_escalates_on_low_confidence`. Apply the framework's prefix or capitalization convention on top (pytest: `test_<scenario>`; Go: `Test<Scenario>`; JS/Jest: `it("<scenario>")`).

A single-word scenario name is acceptable **only** when the enclosing grouping (test class, `describe` block) provides the subject — e.g. a `BatchedJudgeConfig` test class with a `frozen` test, making the full test ID unambiguous.

## 100% line coverage on production code

Every line in your production source tree must be exercised by tests. Two kinds of exceptions are allowed:

- Lines explicitly marked with the framework's no-cover pragma. Use only for CLI entry points (`main()`, argument parsers) and formatting/print helpers.
- Whole-file exclusions declared in the project's coverage configuration.

Run coverage after implementing a component and write additional tests until no uncovered lines remain. **If a line cannot be reached by any test and isn't an approved exemption, it is dead code and must be removed** (see `code-quality`).

For the concrete pragma syntax and config-file location, see the language skill.

## Three-tier marker concept

Split tests into three tiers. The default test run should execute only the fastest tier; other tiers run on demand or in CI gates.

| Tier | What it covers | Typical time |
|---|---|---|
| **Unit** *(unmarked)* | All production logic | seconds |
| **Integration** | Multi-component flows, data pipelines, report generation | tens of seconds |
| **Slow** | Performance benchmarks, large-volume tests | a minute or more |

When adding new tests:
- Mark cross-component / data-pipeline tests with the integration marker.
- Mark performance benchmarks with the slow marker.
- Pure unit tests get no marker (they run by default).

For concrete marker syntax, see the language skill.

## Fast unit tests; mock external I/O

Aim for unit tests that finish in seconds. Mock external I/O and network calls — those belong in the integration tier, not in unit tests.

Prefer shared-setup fixtures over class-level setUp/tearDown methods, where the framework offers both. The exact fixture mechanism is language- and framework-specific.

## When to run which tier

- After every code change: unit tests only.
- Before committing / Definition of Done: all tiers, including integration and slow.
- Coverage check (component DoD): full run with coverage report.
