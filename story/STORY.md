# Story — Why this kit looks the way it does

Ten recurring patterns drawn from a real Python project's experience writing and maintaining Claude rules — first as a single `CLAUDE.md`, then evolved into a directory of focused skills as the codebase grew across languages. None of these were planned up front. Each is a fix for a problem that actually happened, distilled into a pattern you can recognize in your own project.

Each chapter has the same shape:
- **Pattern** — the one-line lesson.
- **What goes wrong** — the failure mode that motivates it.
- **What works** — the fix that stuck.
- **How to recognize it in your project** — the signal that you should apply this lesson.

---

## 1. Rules are a record of pain, not an aspiration

**Pattern.** Every rule in your skills should encode pain you have already felt, not pain you predict you might feel.

**What goes wrong.** When you write a CLAUDE.md (or skill) from scratch, the temptation is to put every "good practice" you've ever read into it. The result is a 600-line document where most rules feel abstract. The agent follows them, but the rules don't bite where they should — and they bite where they shouldn't, because aspirational rules tend to have ambiguous edges.

**What works.** Start with the bare minimum: language, environment commands, a few non-negotiables. Add a rule when something concrete fails. The lint runner spat 300 warnings on a PR? Now `ruff check` is mandatory before commit. A test for a numeric function missed an off-by-one at the boundary? Now corner-case coverage is mandatory for ordered/numeric inputs. A long Python `**` expression silently widened to `Any` under strict mypy? Now the conventions section names that gotcha and lists three concrete fixes.

The shape of the skill set becomes a record of what the team and the agent have actually struggled with.

**How to recognize it in your project.** If you read a rule back to yourself and ask "did we actually have a problem with that?", and you can't remember a specific incident, that rule is aspirational. Either find the incident, find a better articulation of the rule, or delete it.

---

## 2. Scope: skills are HOW, not WHAT

**Pattern.** Skills are for *how to work* on the codebase. They are not for *what the codebase does*.

**What goes wrong.** The temptation when starting is to pile project context into your rules: a project overview, a domain glossary, the package structure, the data model, the deployment pipeline. This is project knowledge, not working rules. It bloats the file (every loaded line costs context), and it duplicates information that lives — and should live — in architecture documents alongside the code.

**What works.** Move project knowledge out of skills into dedicated architecture documents (`docs/design/`, `docs/architecture/`, whatever your project uses). Leave skills focused on:
- Architecture invariants (5–10 hard "must-never-violate" bullets — the *constraints*, not the *concepts*)
- Development strategy (skeleton-first, one component per session, definition of done)
- Code style, testing, conventions
- Commit format
- Common commands

Domain concepts, package structure, data flow diagrams — those go in their own files. Skills may *reference* them, but they must not contain them.

**How to recognize it in your project.** If a section in a skill describes what the system *is* rather than how to *change* the system, it belongs in an architecture document.

---

## 3. The thin-index pattern

**Pattern.** Keep a thin `CLAUDE.md` (at `.claude/CLAUDE.md`, or `~/.claude/CLAUDE.md` for user-level installs) that lists the skills available under `skills/`. Rules live in the skills, not in the index file.

**What goes wrong.** Two failure modes pull in opposite directions:
- If every rule lives in `CLAUDE.md`, the file becomes a 400-line markdown document loaded into context every session — most of it irrelevant to the task at hand.
- If rules live only in `skills/` without a discoverable index, Claude Code loads the auto-discovered `CLAUDE.md` (empty or minimal) and the agent never finds the skills.

**What works.** Two layers:
- A thin `CLAUDE.md`: a navigation table listing each skill and a one-liner about when to invoke it. The index file stays under 50 lines.
- The actual rules live in `skills/<name>/SKILL.md`, each with YAML frontmatter (`name`, `description`, optionally `when_to_use`, `paths`, `user-invocable`) so Claude Code can auto-trigger them when relevant.

The index file satisfies Claude Code's auto-discovery contract and serves as a map. The skills can grow to whatever size their domain demands, and they only load when relevant.

Claude Code accepts the index at any of: `~/.claude/CLAUDE.md` (user-level — applies to all projects), `<project>/.claude/CLAUDE.md` (project-level), or `<project>/CLAUDE.md` (legacy root location). All discovered files are concatenated, so user-level and project-level layer cleanly.

**How to recognize it in your project.** If your `CLAUDE.md` is over 100 lines, you are paying context for things that should be lazy-loaded skills. If your skills exist but the index doesn't reference them at all, the agent may never invoke them.

---

## 4. Token economy

**Pattern.** Every line in always-on context (the `CLAUDE.md` index, plus any skill that auto-triggers on every session) costs tokens, every session, forever. Compress aggressively. Push detailed rules into on-demand skills. Generate indexes for things that are not normally needed but must be on tap.

**What goes wrong.** The natural tendency is to write rules thoroughly and load liberally. If your always-on context is 400 lines and links to five other documents that total 3,000 lines, that's 3,400 lines of context the agent loads (or considers loading) at the start of every conversation. Sessions get slower, more expensive, and lose room for the actual problem the agent is being asked to solve.

**What works.** Three complementary moves:
- **Aggressive compression in skills themselves.** Trim every redundant phrase. Resist the urge to repeat a rule three different ways. If a paragraph and a code example say the same thing, keep one. Treat every line like an annotation on something the reader can already see.
- **Skills load on demand.** A skill is invoked only when the user types `/skill-name` or when its description matches the task. A `/python` skill costs zero tokens until the agent is doing Python work.
- **Generated indexes for the heavy reference material.** Long architecture documents do not all need to be in context. A small generator can parse them and emit a single `CONTEXT.md` containing: a heading hierarchy with line numbers, a concept index with file:line references, function/class signatures with one-line descriptions, file hashes for staleness detection. The agent loads `CONTEXT.md` instead of the full corpus and can read specific sections of source documents on demand.

The net effect: a session starts with the bare minimum loaded, and the agent has cheap navigation to everything else.

**How to recognize it in your project.** If a single Claude session loads more than ~5,000 lines of always-on documentation before any real work starts, you are over the budget. The fix is not to drop content; the fix is to compress, lazy-load (skills), and index.

---

## 5. Auto-stage generated docs

**Pattern.** Anything that is generated must be regenerated and staged automatically. The instant a generated document can drift, it does.

**What goes wrong.** You write a generator (for `CONTEXT.md`, for an API docs page, for a SAST rules reference). Initially you run it after every relevant change. Then someone else makes a change and forgets. Then you forget. Within a few weeks the generated file refers to functions that have been renamed, parameters that have been removed, sections that no longer exist. The agent loads stale information and acts on it.

**What works.** A pre-commit hook that:
1. Detects whether any of the source files for the generator are part of the commit.
2. If so, runs the generator's `--check` mode (validates source structure, exit 1 = warnings, 2 = errors).
3. Regenerates the output and `git add`s it as part of the same commit.
4. On errors, blocks the commit until the source files are fixed.

The hook is short — under 100 lines of bash — and it lives in `tools/` (so it is reviewable in pull requests) with a one-liner install instruction (`cp tools/pre-commit .git/hooks/pre-commit`). The discipline is automatic: contributors can't forget because they can't commit without the regeneration running.

**How to recognize it in your project.** Open any generated document in your repo and check whether its content matches the source it was derived from. If it does not, you have drift. If you have drift now, you will have more drift next month. Pre-commit auto-staging is the lowest-friction fix.

---

## 6. External rule ingestion with explicit precedence

**Pattern.** When you absorb rules from outside the project (a vendor's SAST rules, a style guide, a security checklist), declare which side wins on conflict.

**What goes wrong.** External rule sets are useful: SAST rules from a vendor catch security issues your team would not otherwise know about; an industry style guide encodes language-specific patterns. The trap is that external rules and internal rules sometimes disagree. A SAST tool may say "function may have up to 200 lines"; your `/code-quality` skill may require ≤ 30 lines. The agent reads both, sees the conflict, and either (a) picks one arbitrarily, (b) picks the more permissive one (the most common failure mode), or (c) escalates with "the rules conflict, what should I do?" — burning a turn and producing nothing.

**What works.** A short, explicit precedence note at the point where the external rules are referenced. One line is enough: *"Where a SAST rule is more permissive than a project skill, the project skill wins. SAST rules are a floor, not a ceiling."* The note removes ambiguity without listing every possible conflict in advance.

Equally important: keep the external rules in their own file *next to the skill that uses them* (e.g. `.claude/skills/python/python-sast.md` lives alongside `SKILL.md`). Regenerate them when they change. Do not paraphrase external rules into the skill body itself — paraphrasing drifts, and a one-line precedence rule covers all conflicts uniformly. Keeping the reference inside the skill directory also makes the install a single directory copy.

**How to recognize it in your project.** If a skill quotes or paraphrases rules from any external source, ask yourself: when this conflicts with my internal rules, which side wins? If you can't answer in one sentence, your skill can't either.

---

## 7. Write for the literal reader

**Pattern.** Write your skills as if every reader will take the most literal possible interpretation of every word. Because, increasingly, that's exactly what happens.

**What goes wrong.** A rule that reads naturally to a human ("methods should generally be short") is ambiguous to a literal reader. Should generally? When shouldn't they be? What's "short"? The agent picks an interpretation, and over time the interpretations drift in directions no one anticipated. Worse: stricter LLMs follow rules more literally than older ones, so a skill that worked fine with one model version exposes ambiguities under the next.

What goes wrong specifically:
- Aspirational verbs ("should", "tries to", "generally", "usually") leave the reader to fill in the gap.
- Numeric thresholds without units or operators ("methods short") are uninterpretable.
- Rules without examples for non-obvious cases get applied wrong on the boundary cases.
- Exceptions that exist informally in the team's mind but are not written down become invisible to the agent — so the agent applies the rule even where the team wouldn't.

**What works.** Re-read every rule with a literal-reader pass and:
- Replace every "should" or "generally" with either a concrete command ("`uv run ruff check .` must return zero errors") or an explicit allowed range ("methods ≤ 30 non-blank lines").
- Replace every numeric heuristic with a comparison operator and a unit.
- Add a code example for any non-obvious rule. The example is the disambiguator.
- Carve out exceptions explicitly. If a rule has a known exception, write it down with the *reason* attached, so a literal reader knows when to apply the exception and when not to. Example: "CQRS at method level… The accepted exceptions are: (1) factory methods that construct and return a new object without touching existing stored state, (2) tick-level orchestration methods whose return value is a summary of the work performed for the single caller that follows."
- Avoid words like "trivial", "simple", "obvious" — they expand under interpretation.

**How to recognize it in your project.** Pick a rule and ask: could a literal reader, with no domain context, follow it correctly? If you find yourself wanting to add "of course you wouldn't apply this to X", X is the missing exception.

---

## 8. Reality-filter directives belong in their own skill

**Pattern.** Anti-hallucination rules are independent of project rules. Keep them in their own skill so they can be reused, replaced, or audited without touching the development guide.

**What goes wrong.** Anti-hallucination rules — "never present inferred content as fact", "label unverified claims", "ask for clarification rather than guessing" — are model-behavior rules, not project rules. If you embed them in a code-quality skill or a language bundle, they become indistinguishable from rules about formatters and test markers. Two consequences:
- When you find a better articulation of an anti-hallucination rule (industry research moves), you have to surgically edit a skill that also contains unrelated rules.
- When another project wants to adopt your reality-filter (or replace it with theirs), they have to extract it from your skill rather than copying one document.

**What works.** A separate skill (`/verify-claims` or similar) with only the reality-filter directives. The `CLAUDE.md` index references it next to the development skills. The skill body is small (under 20 lines) and is structured as a flat bullet list of behavior rules.

This makes the reality-filter portable: any project can drop your skill in unchanged. It also makes the document inspectable on its own — a security or compliance review of "what does this project tell its agents about hallucination" is one short skill, not a grep through 400 lines of mixed rules.

**How to recognize it in your project.** Search your skills for words like "verify", "speculate", "inference", "guess". If those rules are scattered through multiple skills, factor them into a single sibling skill.

---

## 9. Environment lessons count

**Pattern.** OS-level and platform-level gotchas that bite the agent are part of your skills, not just developer folklore.

**What goes wrong.** Some failure modes are not in any code or test. The system goes to sleep mid-run and severs open TCP connections; the connections appear half-open to the client library; the agent's `httpx` requests hang well past their timeout. The agent reports "the workers are stuck" without realizing the OS is the cause. A new contributor (human or agent) hits the same problem the next month.

What goes wrong specifically:
- macOS: idle sleep severs TCP. `caffeinate -i <command>` keeps the system awake for the duration of the wrapped command and cleans up on exit.
- Containers: ulimit defaults silently truncate file handles for long-running processes.
- GPU drivers: a driver reset clears CUDA contexts mid-run.
- Network: residential ISPs sometimes do connection-table aging on long-lived sockets.

**What works.** A platform-named environment skill (`/macos-environment`, `/linux-environment`, `/container-environment`) listing each failure mode that has actually occurred, with the workaround. One paragraph per lesson. Each entry has the *symptom* (so the agent can recognize it next time), the *cause* (so the agent doesn't waste turns guessing), and the *fix* (so the agent can apply it). Add to this skill as new environment lessons accumulate; do not preemptively populate it.

The lesson does not have to be language-specific. A `caffeinate -i` recipe is just as relevant to a Rust project on macOS as to a Python one.

**How to recognize it in your project.** Whenever the agent (or you) finds yourself debugging something that turns out to be the OS, the runtime, or the network — not your code — that's an environment lesson. Write it down before the next person hits it.

---

## 10. Decompose by task; bundle by language

**Pattern.** Cross-cutting engineering concerns (planning, testing philosophy, code quality, commit format) should be split into one skill per task. Language-specific details (tooling, idioms, gotchas) should be bundled into one skill per language.

**What goes wrong.** Two failure modes again pull in opposite directions:
- If you split *everything* by task, you end up with `python-style`, `python-test`, `python-conventions`, `ansible-style`, `ansible-test`, etc. — N×M skills, each tiny, each requiring multiple invocations to cover one task.
- If you bundle *everything* by language, you load all of `/python` (style + test + commits + planning) when all you wanted was the testing philosophy. And the planning rules duplicate across language bundles.

**What works.** Two axes, used differently:
- **Cross-cutting concerns are split per task.** A session planning a feature loads `/plan-feature` without loading `/python`. A session writing tests loads `/test-discipline` regardless of language. A session committing loads `/commit-changes`. These skills are language-agnostic and small.
- **Language specifics are bundled per language.** A session working in Python loads `/python` and gets style + tooling + testing + idioms together. The Python-specific rules don't live in `/test-discipline` (which is language-neutral); the pytest markers and `uv run pytest` commands live in `/python`.

The split holds even for OOP rules: `/code-quality` covers universal block-level rules (DRY, ≤30-line units, max nesting); `/oop-design` covers class-level rules (composition over inheritance, CQRS, dispatch dicts) that apply to any class-based language. A future Go skill would reference `/code-quality` and partially `/oop-design`; a Terraform skill would reference only `/code-quality` because there are no classes.

**How to recognize it in your project.** If you find yourself copying the same testing philosophy or commit format into every language skill, factor it out into a cross-cutting skill. If you find yourself invoking three skills to cover one Python task (`/python-style` + `/python-test` + `/python-conventions`), bundle them.
