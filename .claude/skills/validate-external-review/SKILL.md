---
name: validate-external-review
description: Use when the user pastes a review from another tool (Gemini, ChatGPT, a human reviewer, a CI report) and asks to validate, check, address, or fix the points. Enforces classify-before-fix — every numbered item is labeled VALID / INVALID / ALREADY-FIXED / NEEDS-CLARIFICATION with one-line justification before any code change.
when_to_use: When the user pastes a review (numbered items, "Recommendation:" blocks, "Critical issues" sections, line-by-line critique) and asks to validate, recheck, address, or work on it.
user-invocable: false
---

# Validate External Review

## Classify before fixing

When the user pastes an external review and asks you to "check," "validate," "verify," "recheck," or "address" the points, do this *before* changing any code:

1. **Parse the review into discrete items.** Numbered points, bullets, or `Recommendation:` blocks each become one item.
2. **For each item, output a one-line classification:**
   - **VALID** — correctly identifies a real issue in the current codebase. Cite file:line.
   - **INVALID** — wrong (factual error, misreads code, would cause a regression, or contradicts an explicit design decision recorded in the spec/CLAUDE.md). Cite the file:line that disproves it.
   - **ALREADY-FIXED** — was real but addressed earlier in this branch or session. Cite the commit hash or message.
   - **NEEDS-CLARIFICATION** — ambiguous or codebase state unclear. State the specific question.
3. **Stop and wait for confirmation** before implementing any fixes. The user picks which VALID items to apply.

## Output format

```
Review validation:

1. <short item summary> — VALID. <justification with file:line>
2. <short item summary> — INVALID. <justification with file:line>
3. <short item summary> — ALREADY-FIXED. <commit hash or session reference>
4. <short item summary> — NEEDS-CLARIFICATION. <one specific question>

Items to fix (VALID): 1, 5, 7. Proceed?
```

## On repeat reviews: persist the dismissal rationale

If a re-review raises an item you previously classified as INVALID, do not just re-dismiss it. Either:

- Append the dismissal rationale to the relevant spec / design doc / CLAUDE.md so future reviewers see it, **or**
- If no such doc exists, propose where to record it before re-dismissing.

This breaks the loop where the same INVALID claim keeps getting raised and re-dismissed.

## Never merge classification with fixing

Even when most items are obviously valid, output the full classification block first. Don't skip to "I'll just fix these" — the classification is the value the user is asking for, and it lets them veto items they disagree with before code changes happen.
