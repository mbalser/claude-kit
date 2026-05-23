# Claude Instructions

This project organizes Claude's working knowledge as **skills** under `.claude/skills/`. Skills load on demand: most auto-trigger from their `description`, `when_to_use`, and `paths` frontmatter (you do not type them); the three workflow skills can also be invoked explicitly by typing `/name`. Project-level subagents live under `.claude/agents/` (e.g. `code-reviewer`, `test-writer`) and are dispatched via the `Agent` tool — not auto-triggered.

## Cross-cutting skills (any language)

| Skill | Trigger | Notes |
|---|---|---|
| `verify-claims` | auto | Before stating LLM behavior or hard guarantees; enforces reality-filter labels. |
| `/plan-feature` | auto + `/` | When planning a new component or laying out a feature. DoD checklist, reviewer dispatch, subagent model selection. |
| `code-quality` | auto | Universal block-level engineering rules — DRY, ≤30-line units, max nesting 2, single responsibility, secrets via env vars. |
| `surgical-edits` | auto | Edit-scope discipline for narrow changes. Every changed line traces to the request; no drive-by refactors or style fixes; mention pre-existing dead code rather than deleting it. |
| `oop-design` | auto | Class-based design rules — composition over inheritance, CQRS, dispatch tables. Pair with class-based language skills. |
| `test-discipline` | auto | Testing philosophy — happy + error pair, boundary values, 100% coverage, three-tier markers. |
| `goal-driven-execution` | auto | Workflow discipline for bug fixes and multi-step changes. Reproduce-first (failing test before fix); refactors require suite green before and after; multi-step plans with per-step verify checks. |
| `/commit-changes` | auto + `/` | Authoring git commit messages. Verbose body, prefix conventions, ≤72-char subject. |
| `/context-index` | auto + `/` | Configure the auto-regenerated `CONTEXT.md` for projects with multiple long source docs. Describes project-level tooling; not self-contained at user level. |
| `macos-environment` | auto | macOS gotchas — wrap long-running processes in `caffeinate -i` to prevent idle-sleep TCP severance. |
| `validate-external-review` | auto | When the user pastes an external review (from another LLM, a human reviewer, a CI report) and asks to address it. Classify each item VALID / INVALID / ALREADY-FIXED / NEEDS-CLARIFICATION before any code change. |
| `present-options-then-pick` | auto | Before implementing a fix with ≥2 reasonable approaches with materially different trade-offs. Surface labeled options A/B/C with pros/cons, then stop and wait for the user to pick. |

## Language bundles

| Skill | Trigger | Notes |
|---|---|---|
| `python` | auto on `*.py`, `.python-version`, `requirements*.txt`, `pytest.ini`, `mypy.ini` | Pair with `code-quality`, `oop-design`, `test-discipline`, `commit-changes`. Bundles `python-sast.md` (Datadog rules, auto-generated). Hosts the project's Architecture Invariants section and the Python forms for `oop-design`. |
| `bash` | auto on `*.sh`, `*.bash`, `*.zsh` | Pair with `code-quality`, `commit-changes`. Bundles `bash-sast.md`. Stub — non-SAST content pending. |
| `go` | auto on `*.go`, `go.mod`, `go.sum` | Pair with `code-quality`, `test-discipline`, `commit-changes`. Bundles `go-sast.md`. Stub — non-SAST content pending. |
| `ansible` | auto (description only) | Pair with `code-quality`, `test-discipline`. Has its own §4 Architecture Invariants. No `paths` trigger because `*.yml` would match unrelated YAML files (CI configs, docker-compose, OpenAPI specs, etc.) — the description match is more precise. |
| `terraform` | auto on `*.tf`, `*.tfvars`, `*.tftpl`, `terragrunt.hcl` | Pair with `code-quality`, `test-discipline`. Has its own §4 Architecture Invariants. |

## Project agents

Agents are dispatched explicitly via the `Agent` tool (not auto-triggered). They live under `.claude/agents/`.

| Agent | Purpose |
|---|---|
| `code-reviewer` | Reviews implemented code for spec compliance or quality-skill adherence. Pass the spec (compliance mode) or relevant skills (quality mode) in the prompt; the agent fixes issues found. |
| `test-writer` | Reads source + coverage report and writes the missing tests to reach the project's coverage target. Dispatched after implementation when any unit lacks happy + error/edge coverage. |

## Other available skills (built into Claude Code)

Claude Code ships built-in skills — `/init`, `/review`, `/security-review`, `/simplify`, `/update-config`, `/loop`, `/schedule`, `/claude-api`, `/keybindings-help`, `/fewer-permission-prompts` — that this kit's skills compose with rather than replace. When a task fits a built-in, prefer it; the kit's skills add project-specific discipline on top.

## How this is organized

- **Cross-cutting skills** are split per task so a session loads only what's relevant (`test-discipline` without `python`, etc.). Each focuses on language-agnostic principles.
- **Language bundles** stay cohesive — a Python session typically wants style + tooling + testing + idioms together, so they ship as one skill. Each language bundle hosts its own Architecture Invariants section for project-specific hard rules.
- **Long auto-generated reference data** (e.g. SAST tables) ships *inside* the skill that uses it (e.g. `.claude/skills/python/python-sast.md`), so install is a single directory copy and each skill is self-contained.
- **Kit maintenance scripts** live in `tools/` — `extract_sast_rules.py` regenerates SAST tables; `validate_skills.py` enforces the kit's structural invariants (frontmatter, cross-references, CLAUDE.md listings); `pre-commit` is the kit's composite git hook that runs the validator and delegates to skill-bundled hooks (e.g. `context-index`).
- **Skill-bundled scripts** live inside the owning skill's `scripts/` subdirectory — e.g. `context-index` ships `generate_context.py` and `pre-commit` under `.claude/skills/context-index/scripts/`. Skills reference their bundled scripts via `${CLAUDE_SKILL_DIR}/scripts/...`.
- **`auto` vs `auto + /`** — `auto` means the skill has `user-invocable: false`; Claude invokes it automatically when its frontmatter matches the context, but users cannot type it. `auto + /` means the skill is also user-invokable: the three workflow skills (`/plan-feature`, `/commit-changes`, `/context-index`). In cross-references, non-invokable skills appear without a leading slash (e.g. `code-quality`); the three workflow skills appear with a slash (e.g. `/plan-feature`).

## Adding a new skill or agent

### Skill (`.claude/skills/<name>/SKILL.md`)

Required frontmatter:

- `name` — kebab-case, matches the directory name.
- `description` — short summary used for auto-trigger and the listing.
- `when_to_use` — one-line trigger phrase ("When the user asks to...").
- `user-invocable` — `false` by default; set `true` only for workflow skills the user types as `/name`.

Optional:

- `paths` — YAML list of file globs (e.g. `["*.py", "pyproject.toml"]`). When set, the skill auto-loads when matching files are touched.

Conventions:

- In cross-references, prefix with `/` **only** for invokable skills (`/plan-feature`, `/commit-changes`, `/context-index`). All other skill references use backticks without a slash (`code-quality`, `test-discipline`).
- Add a row to the relevant table above.

### Agent (`.claude/agents/<name>.md`)

Required frontmatter:

- `name` — kebab-case, matches the filename stem.
- `description` — when the main session should delegate to this agent.

Optional:

- `tools` — comma-separated tool list (typically `Read, Edit, Write, Grep, Glob, Bash`).
- `model` — pin to `opus[1m]` for reviewer-grade work; omit to inherit the session model.

Add a row to the Project agents table above. Agents are dispatched explicitly via the `Agent` tool, never auto-loaded.

### Validate before committing

Run `python tools/validate_skills.py` (or rely on the `tools/pre-commit` hook that wraps it) to confirm:

- frontmatter is complete,
- cross-references use the slash convention,
- every skill and agent appears in this CLAUDE.md.
