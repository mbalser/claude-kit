# Project-Level Skills Customization — Staged Plan

> **When to use this plan.** This kit is primarily designed for **user-level install** (`cp -r .claude/* ~/.claude/`) — see the repo README for that. Use this plan only when you need **project-specific overrides** on top of the user-level baseline: different invariants, a different toolchain, a project-only SAST configuration, etc.

> **For Claude:** Execute this plan one phase at a time. Each phase has a goal, steps, a deliverable, and a verification command. After completing each phase, post a short status update and pause for the user to confirm before moving on.

This plan walks you through building **project-level skill overrides** on top of an existing user-level install. The output mirrors the structure of this kit:

- A thin `CLAUDE.md` inside `<project>/.claude/CLAUDE.md` (project skill index, concatenated with user-level).
- Project-specific override skills under `<project>/.claude/skills/` (override the user-level skills of the same name).
- Optionally: auto-generated reference data shipped *inside* a skill directory (e.g. `<project>/.claude/skills/python/python-sast.md`), and a context-generator + pre-commit hook in `<project>/tools/`.

The plan assumes you have already cloned this kit alongside or above your project, so you can copy files from it. Set the kit path so the plan's copy commands resolve:

```bash
export EXPORT_DIR="<path-to-this-kit>"
```

---

## Phase 1 — Discovery

**Goal.** Inventory facts about the project before authoring rules. You cannot write good rules without knowing what the project actually uses.

**Steps.**

1. Identify each language used and its version (Python `--version`, `go version`, `terraform version`, `ansible --version`, etc.). Multi-language projects need one language bundle per language.
2. Identify the package manager / dependency tool per language (`uv`, `poetry`, `cargo`, `go mod`, `npm`, `terraform init`, etc.).
3. Identify the linter, formatter, type checker, and test runner for each language.
4. List every auto-generated doc in the project (`find . -name '*.md' | xargs grep -l 'auto-generated\|do not edit'`).
5. List external rule sources you intend to follow (vendor SAST, internal team style guide, language-level PEP / RFC). Note the URL or repo path for each.
6. Note environment quirks: OS, container runtime, any external services the agent connects to (LLM endpoints, databases, message queues), any known platform gotchas already in team memory (sleep/TCP, ulimit, GPU drivers).

**Deliverable.** A short notes file at `/tmp/claude-skills-discovery.md` (you do not commit this — it informs later phases). Format:

```markdown
- Languages / versions:
- Package managers:
- Linter / formatter / type checker / test runner per language:
- Auto-generated docs:
- External rule sources:
- Environment quirks:
```

**Verify.**

```bash
test -f /tmp/claude-skills-discovery.md && wc -l /tmp/claude-skills-discovery.md
```

Expected: file exists, has at least 6 non-empty lines.

---

## Phase 2 — Skeleton

**Goal.** Create the project's `.claude/` directory. After this phase, Claude Code's auto-discovery sees `<project>/.claude/CLAUDE.md` (concatenated with the user-level one) and project-specific skill overrides at `<project>/.claude/skills/<name>/`.

**Steps.**

1. Create the directory tree:

   ```bash
   mkdir -p .claude/skills references
   ```

2. Decide which skills need project-specific overrides. The user-level install already provides the baseline — you only copy a skill into the project if you intend to change it. Common candidates:

   - `architecture-invariants` (always project-specific — the bullets describe *this* project's hard rules).
   - A language bundle whose toolchain differs from your user-level default (e.g. project uses `poetry`, user-level assumes `uv`).
   - `python-sast` reference if you ingest different SAST rules per project.

   For each candidate, copy the user-level skill into the project's `.claude/skills/`:

   ```bash
   cp -r "$EXPORT_DIR/.claude/skills/architecture-invariants" .claude/skills/
   # add others as needed
   ```

3. Optional: create a project-level `CLAUDE.md` for project-only notes (concatenated after the user-level one):

   ```bash
   touch .claude/CLAUDE.md
   ```

   Use this for project-specific environment quirks, references to architecture docs, etc. Do not duplicate the skill index — the user-level `~/.claude/CLAUDE.md` already provides it.

**Deliverable.** A project's `.claude/` directory containing only the skills you actually want to override (plus an optional project-level CLAUDE.md).

**Verify.**

```bash
ls -la .claude/
```

Expected: `.claude/skills/` contains one directory per skill you decided to override; each directory contains `SKILL.md`. The user-level install handles the rest.

---

## Phase 3 — Architecture invariants

**Goal.** List 5–10 must-never-violate rules unique to your system. The `/architecture-invariants` skill currently has placeholder bullets — replace them with your actual invariants.

**Steps.**

1. Open `.claude/skills/architecture-invariants/SKILL.md`.
2. Replace the example bullets with your real invariants. Each invariant must be:
   - A hard constraint (breaking it = bug, not stylistic).
   - Specific to your system (not a generic language rule — those go in `/code-quality` or `/oop-design`).
   - Stated as a positive imperative or a clear prohibition. Examples:
     - "Database writes go through the `Repository` layer; no direct `engine.execute(...)` from business logic."
     - "Background jobs commit at the end of every task; no long-lived transactions."
     - "Configuration is read at startup only; runtime mutation is forbidden."
3. Cap the list at 10. If you have more, you have rules, not invariants — move the overflow to `/code-quality`, `/oop-design`, or the language skill.

**Deliverable.** A populated invariants skill with 5–10 project-specific bullets.

**Verify.**

```bash
grep -c '^- ' .claude/skills/architecture-invariants/SKILL.md
```

Expected: between 5 and 10 bullet lines after the placeholder text is removed.

---

## Phase 4 — Tune the language bundles

**Goal.** Each language bundle ships with sensible defaults (Python uses `uv`, etc.). If your stack differs, adjust the bundle in place; if a rule doesn't apply, delete it. **Do not** keep rules you don't enforce — the agent will follow them.

**Steps (per language bundle you kept).**

1. Open the bundle's `SKILL.md`.
2. Walk top to bottom and adjust:
   - **Tooling section** — replace `uv` with `poetry`/`pip-tools` if applicable; update install/run commands.
   - **Code style / idioms** — keep what you agree with; delete what you don't.
   - **Testing section** — adjust marker names, coverage commands, file layout if your project differs.
   - **Common commands block** — replace `<your_package>` placeholders with your actual package name.
3. Save and reread the file end-to-end. The reread is the most important step — until you have read it through once, you are not done.

**Deliverable.** A language bundle skill that reflects your project's actual toolchain.

**Verify.**

```bash
wc -l .claude/skills/python/SKILL.md     # adjust per language
```

Expected: between ~80 and ~250 lines depending on how many sections you kept.

---

## Phase 5 — External rule ingestion (optional)

**Goal.** If you use vendor SAST rules or another external rule source, scrape them into the language skill directory (e.g. `<project>/.claude/skills/python/python-sast.md`) and confirm the precedence rule in the language skill body.

**Skip this phase if you are not using external rules.**

**Steps.**

1. Copy the SAST scraper:

   ```bash
   mkdir -p tools
   cp "$EXPORT_DIR/tools/extract_sast_rules.py" tools/extract_sast_rules.py
   ```

2. Install playwright + chromium (one-time):

   ```bash
   pip install playwright && playwright install chromium
   ```

3. Run the scraper to generate the reference file:

   ```bash
   mkdir -p references
   python tools/extract_sast_rules.py -o .claude/skills/python/python-sast.md
   ```

   (This takes a few minutes.)

4. Confirm the precedence note already exists in the language skill (`/python` ships with one). If not, add: *"Where a SAST rule is more permissive than a project skill, the project skill wins. SAST rules are a floor, not a ceiling."*

**Deliverable.** `tools/extract_sast_rules.py`, `.claude/skills/python/python-sast.md`, plus the precedence rule in `/python`.

**Verify.**

```bash
test -f tools/extract_sast_rules.py && wc -l .claude/skills/python/python-sast.md
```

Expected: scraper file present; SAST rules file ~900 lines.

---

## Phase 6 — Generated-doc tooling (optional)

**Goal.** If your project has multiple long source documents that you want Claude to reference efficiently, install the context generator and pre-commit hook.

**Skip this phase if you do not have at least 2–3 long-form source docs (architecture, glossary, research notes) that change often.**

**Steps.**

1. Copy the tools:

   ```bash
   mkdir -p tools
   cp "$EXPORT_DIR/tools/generate_context.py" tools/generate_context.py
   cp "$EXPORT_DIR/tools/pre-commit" tools/pre-commit
   chmod +x tools/pre-commit
   ```

2. Edit `tools/generate_context.py`. Each `# CONFIGURE-HERE:` block is a place you must fill in:
   - `SOURCE_FILES` — your tracked docs, as `(relative_path, short_description)` tuples. Relative to `--source-dir`.
   - `key_terms` — concepts you want the index to cover. Each entry is `(term, short_description)`.
   - `skip_names` — table-header words the parameter extractor should ignore.
   - `CROSS_REF_RE` — extend if your docs link by document name (default matches numeric section references).
   - The architecture summary code block — paste a short diagram of your system.

3. Edit `tools/pre-commit`. Replace `SOURCE_FILES=""` with the same paths as in step 2 (space-separated).

4. Install the hook:

   ```bash
   cp tools/pre-commit .git/hooks/pre-commit
   ```

5. Validate:

   ```bash
   python tools/generate_context.py --check --source-dir docs
   ```

   Expected: exit 0 (or exit 1 with warnings you can address). Exit 2 means a configured source file is missing — fix that.

6. Generate the first `CONTEXT.md`:

   ```bash
   python tools/generate_context.py --source-dir docs --output docs/CONTEXT.md
   ```

7. Confirm the `/context-index` skill is present and accurate.

**Deliverable.** Working pre-commit hook that auto-stages `CONTEXT.md` whenever a tracked source file is part of a commit.

**Verify.**

```bash
test -x .git/hooks/pre-commit && python tools/generate_context.py --check --source-dir docs
```

Expected: hook is executable; check exits 0 or 1 (not 2).

---

## Phase 7 — Literal-reader strictness pass

**Goal.** Re-read every line in your skills with the most literal possible interpretation. Resolve every ambiguity inline.

**Steps.**

For each rule in each `SKILL.md`, ask:

1. **Does it use an aspirational verb?** ("should", "tries", "generally", "usually", "ideally"). If yes, replace with a concrete command or an explicit allowed range.
2. **Does it use a numeric heuristic without a unit or comparison operator?** ("methods short", "tests fast"). If yes, add the operator and unit ("methods ≤ 30 non-blank lines", "unit tests ≤ 1 second per test").
3. **Is the rule non-obvious?** If yes, add a code example for the boundary case. The example is the disambiguator.
4. **Are there exceptions that exist informally in the team's mind?** If yes, write them down with the *reason* attached. A literal reader cannot apply an unwritten exception.
5. **Does the rule contain "trivial", "simple", "obvious", "clearly"?** If yes, replace with concrete criteria. Those words expand under interpretation.

For each environment lesson in the `/macos-environment` skill (or any environment skill you add), make sure it has:
- The **symptom** (so the agent recognizes it).
- The **cause** (so the agent does not waste turns guessing).
- The **fix** (so the agent can apply it).

**Deliverable.** Every skill re-read with the literal-reader lens, all ambiguities resolved.

**Verify.** Run a self-check grep:

```bash
grep -nE '\b(should|tries|generally|usually|ideally|trivial|simple|obvious|clearly)\b' .claude/CLAUDE.md .claude/skills/*/SKILL.md ~/.claude/CLAUDE.md ~/.claude/skills/*/SKILL.md 2>/dev/null
```

Expected: every match has a defensible reason for being there. If there is even one you can't justify, you are not done with this phase. The grep covers both project-level overrides and your user-level baseline so you don't miss any aspirational language.

---

## Phase 8 — Environment lessons (ongoing)

**Goal.** Build a habit of recording OS- and platform-level gotchas as they happen.

This is not a one-shot phase — it runs forever. Each time the agent (or you) spends meaningful time debugging something that turns out to be the OS, the runtime, or the network rather than your code, append a short note to the relevant environment skill (`/macos-environment` for macOS, or create `/linux-environment`, `/container-environment`, etc. as needed).

**Each entry has three parts.**

1. **Symptom** — the observable effect that should make a reader recognize the issue next time. ("Workers hang past timeout when running multi-hour jobs.")
2. **Cause** — the underlying mechanism, in one sentence. ("macOS idle sleep severs open TCP, leaving the client with half-open sockets.")
3. **Fix** — the exact command or settings to apply. ("Wrap long-running commands in `caffeinate -i <command>` to prevent idle sleep for the wrapped process's lifetime.")

**Verify (once, at the end of Phase 8 first pass).**

```bash
grep -A3 -E 'Symptom|Cause|Fix' .claude/skills/macos-environment/SKILL.md
```

Expected: at least one lesson with all three parts.

---

## Done

After Phase 8 your project has:

- `<project>/.claude/CLAUDE.md` (optional) for project-specific notes, concatenated with the user-level `~/.claude/CLAUDE.md`.
- Project-level override skills under `<project>/.claude/skills/` for whatever needed to differ from your user-level baseline (typically `architecture-invariants` and possibly a language bundle).
- The user-level baseline continues to provide all the cross-cutting skills, environment skills, and language bundles that didn't need overriding.
- An environment skill with at least one recorded lesson (project-level or user-level, depending on where the lesson belongs).
- Optionally: a SAST rules reference shipped inside the language skill (e.g. `<project>/.claude/skills/python/python-sast.md`) and a context-generator + pre-commit hook in `<project>/tools/`.

**Keep editing.** Skills are living documents. Every time a rule fails (the agent did the wrong thing because the rule was ambiguous, or did the right thing for a stupid reason because the rule didn't exist) — that is a signal to update the relevant skill.

The story document at `story/STORY.md` (if you copied this kit alongside your project) describes the patterns that motivated this plan. Re-read it occasionally; recognize the patterns when they recur.
