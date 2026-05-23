---
name: goal-driven-execution
description: Use when fixing a bug or planning a multi-step change. Transform vague tasks ("fix the bug", "refactor X") into verifiable goals — write the failing test that reproduces a bug before fixing it; for refactors, ensure tests pass before and after; for multi-step work, write a brief plan where each step has its own verify check.
when_to_use: When fixing a bug, planning a multi-step change, or any task whose success criterion is not already obvious. Pair with `/plan-feature` for feature-scale planning.
user-invocable: false
---

# Goal-Driven Execution

## Bug fixes start with a failing reproduction test

Before changing any production code for a bug fix:

1. Write a test that reproduces the bug. Run it. Confirm it fails — and that it fails for the reason described in the report.
2. Implement the fix.
3. Run the test again. Confirm it now passes.
4. Run the rest of the suite. Confirm no regression.

A bug fix without a reproduction test is a guess. The reproduction test proves the bug was real, proves the fix addresses it, and locks in detection if the regression returns. See `test-discipline` for the quality rules that apply to the reproduction test itself (happy + error pair, boundary values, naming).

## Refactors require the suite green before and after

A refactor must not change observable behavior. Run the full test suite *before* starting and confirm it is green; run it *after* and confirm the same set of tests still passes. If either run is red, the refactor either started on broken ground or introduced behavior change — neither qualifies as "a refactor."

## Multi-step work: brief plan with per-step verify

When a task has more than two or three steps, write the plan inline before coding, with each step paired to a concrete check:

```
1. <step>  → verify: <observable check>
2. <step>  → verify: <observable check>
3. <step>  → verify: <observable check>
```

The `verify:` half is the load-bearing part. "Make it work" is not a verify. "Test `foo_handles_empty_input` passes" or "endpoint returns 200 on /search?q=bar" is a verify. Strong per-step verifies let the agent loop independently; vague ones force re-clarification mid-stream.

This inline format is for ad-hoc multi-step work *within a single response*. Feature-scale planning with Definition of Done, reviewer dispatch, and subagent model selection belongs in `/plan-feature`.
