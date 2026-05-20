---
name: present-options-then-pick
description: Use before implementing a fix or change where two or more reasonable approaches have materially different trade-offs (architecture, library choice, behavioral semantics, data model). Present labeled options A/B/C with one-line pros and cons, then stop and wait for the user to pick — do not silently commit to one approach.
when_to_use: Before implementing a fix or change where the choice of approach is not obvious from existing conventions and the alternatives differ in trade-offs the user might care about.
user-invocable: false
---

# Present Options, Then Pick

## When to surface options

Before implementing a fix or change, ask: *are there ≥2 reasonable approaches with materially different trade-offs?*

**Surface options when:**

- Two or more approaches each carry a non-trivial cost or benefit the user might care about — performance, memory, dependency footprint, semantic behavior, reversibility.
- The choice locks in something hard to reverse — data model, public API shape, third-party library, on-disk format.
- The codebase's existing conventions don't already resolve the choice.

**Do NOT surface options when:**

- One approach is clearly better given the codebase's existing conventions or style.
- The differences are purely stylistic (naming, file location, formatting).
- The user has already specified the approach in the request.

The point is to prevent silent commitment to one approach, not to interrupt every decision.

## Output format

When options exist, present them *before* writing code:

```
Two reasonable approaches:

A) <name>
   + <one-line pro>
   - <one-line con>
B) <name>
   + <one-line pro>
   - <one-line con>

Pick one, or want me to dig deeper?
```

Use letters (A/B/C), not numbers — keeps option picks visually distinct from numbered review items handled by `validate-external-review`.

If one option is genuinely better, name it as the recommended one ("A (recommended) ..."). Still wait for the user to confirm; do not start implementing.

## Then stop

Once options are surfaced, **stop**. Do not implement either option until the user picks. Do not start implementing "the recommended" option in parallel.

Terse picks like `A`, `B`, `A+C`, `A then B`, or `a)` count as a chosen direction — proceed with that.

## On follow-up "give me options"

If the user explicitly asks for options after you've already started or finished implementing ("give me options to fix", "elaborate options", "what are the alternatives"), treat it as a signal that you should have surfaced options earlier. Surface them now, and lower the threshold for surfacing options for the rest of the session.
