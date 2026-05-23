# claude-guide — a personal Claude Code skill library

A copy-paste-ready kit of **skills** for Claude Code, designed to be installed once at the user level (`~/.claude/`) and used across every project you work on. Distilled from a real Python project's evolution and extended for multi-language work (Python, Bash, Go, Ansible, Terraform, with room for Rust and others).

The kit organizes Claude's working knowledge as 17 focused skills that load on demand — your sessions pay context tokens only for what's relevant to the current task.

## Quick install (user-level)

```bash
# From a clone of this repo:
mkdir -p ~/.claude
cp -r .claude/* ~/.claude/
```

That's it — single directory copy, no path editing. Each skill is self-contained: the Python SAST table ships *inside* `python/`, so there is no separate `references/` directory to manage. Open Claude Code in any project; your skills are now discoverable everywhere. `~/.claude/CLAUDE.md` (the skill index) auto-loads; individual skills auto-trigger per their `description`, `when_to_use`, and `paths` frontmatter.

## Directory map

```
.
├── README.md                          this file
│
├── .claude/                           install root — copies to ~/.claude/
│   ├── CLAUDE.md                      skill index; auto-discovered by Claude Code
│   └── skills/
│       ├── verify-claims/SKILL.md             reality-filter / anti-hallucination
│       ├── architecture-invariants/SKILL.md   hard rules of your system (template)
│       ├── plan-feature/SKILL.md              skeleton-first, DoD, reviewer dispatch
│       ├── code-quality/SKILL.md              universal block-level rules (any language)
│       ├── surgical-edits/SKILL.md            edit-scope discipline (every line traces to request)
│       ├── oop-design/SKILL.md                class-based design rules
│       ├── test-discipline/SKILL.md           testing philosophy (any framework)
│       ├── goal-driven-execution/SKILL.md     reproduce-first for bugs, per-step verify plans
│       ├── commit-changes/SKILL.md            commit message format
│       ├── context-index/SKILL.md             CONTEXT.md generator workflow
│       ├── macos-environment/SKILL.md         macOS gotchas (caffeinate -i)
│       ├── validate-external-review/SKILL.md  classify external review items before fixing
│       ├── present-options-then-pick/SKILL.md surface labeled options A/B/C, wait for pick
│       ├── python/
│       │   ├── SKILL.md                       Python bundle (uv, ruff, mypy, pytest)
│       │   └── python-sast.md                 auto-generated Datadog Python SAST rules
│       ├── bash/
│       │   ├── SKILL.md                       Bash bundle (stub — SAST only for now)
│       │   └── bash-sast.md                   auto-generated Datadog Bash SAST rules
│       ├── go/
│       │   ├── SKILL.md                       Go bundle (stub — SAST only for now)
│       │   └── go-sast.md                     auto-generated Datadog Go SAST rules
│       ├── ansible/SKILL.md                   Ansible best practices
│       └── terraform/SKILL.md                 Terraform best practices
│
├── story/
│   └── STORY.md                       10 thematic chapters: design rationale
├── plan/
│   └── create-claude-md-plan.md       staged plan for project-level customization
└── tools/
    ├── extract_sast_rules.py          Datadog SAST scraper → python-sast.md / bash-sast.md / go-sast.md
    ├── generate_context.py            compresses N source docs into CONTEXT.md
    ├── pre-commit                     auto-regenerates CONTEXT.md on relevant edits
    └── README.md                      how the three scripts fit together
```

## How the skills layout works

- **`.claude/CLAUDE.md`** is a thin skill index. Claude Code auto-discovers it (whether at `~/.claude/CLAUDE.md` or `<project>/.claude/CLAUDE.md`) and concatenates it into context. It lists the skills and a one-liner about each. It does *not* contain rules — rules live in the skills themselves.
- **Cross-cutting task skills** (`verify-claims`, `plan-feature`, `code-quality`, `oop-design`, `test-discipline`, `commit-changes`, `context-index`, `macos-environment`, `architecture-invariants`) are decomposed by task so a session loads only what's relevant. They are language-agnostic.
- **Language bundles** (`python`, `bash`, `go`, `ansible`, `terraform`) stay cohesive: each language ships style + tooling + testing + idioms as one skill. The `/python`, `/bash`, `/go`, and `/terraform` bundles auto-load on file extension via the `paths` frontmatter; `/ansible` triggers from its `when_to_use` description. `/bash` and `/go` are currently stubs — they ship the Datadog SAST table only, with tooling/idiom content to be added in a later pass.
- **Long auto-generated reference data** (e.g. SAST rule tables) ships *inside* the skill that uses it — `.claude/skills/python/python-sast.md` lives next to `SKILL.md`. The skill is self-contained: a single directory copy installs everything, and no separate `references/` directory is needed.
- **Frontmatter conventions:** 9 of the 12 skills use `user-invocable: false` so they don't clutter your `/` menu — Claude still auto-invokes them when relevant. The 3 workflow skills (`plan-feature`, `commit-changes`, `context-index`) remain user-invokable for explicit triggering.

## Adapting the kit to your usage

Most rules are written to be drop-in. A few skills are templates you should personalize:

- **`architecture-invariants/SKILL.md`** — the shipped examples (event-log, edge weights, etc.) come from one specific project. Replace them with your own hard rules (5–10 bullets) per project. Note: this is the *only* skill that is genuinely project-specific. You can either edit `~/.claude/skills/architecture-invariants/SKILL.md` per project (overriding per project, see "Project-level overrides" below) or skip it from the user-level install entirely.
- **Language bundles** — keep the ones you use; delete the ones you don't (`rm -rf ~/.claude/skills/ansible` etc.).
- **`python/SKILL.md`** — if your toolchain differs (poetry instead of uv, pyright instead of mypy), edit the bundle. If you don't want Datadog SAST, remove the SAST section from the skill body and delete `python/python-sast.md`.
- **`macos-environment/SKILL.md`** — skip if you're not on macOS, or repurpose for `linux-environment` / `container-environment` as needed.

## Project-level overrides

Most usage is user-level. But when one project needs different rules, drop a project-specific skill into `<project>/.claude/skills/<name>/SKILL.md` — **it overrides the user-level skill of the same name** (skills don't merge; the higher-precedence one wins).

Typical use cases:

- A project that needs different `architecture-invariants` than your default template.
- A project using `poetry` while your user-level `/python` skill assumes `uv`.
- A project with its own SAST/linting standards that differ from your defaults.

For a staged walkthrough of building project-specific overrides, see `plan/create-claude-md-plan.md`.

## Discovery and precedence rules

- **Skills** load from both `~/.claude/skills/<name>/SKILL.md` (user-level, all projects) and `<project>/.claude/skills/<name>/SKILL.md` (project-level, that project only). When a skill exists at both levels with the same name, **user-level wins** — they do not merge. Override per-project by editing the project's own copy.
- **`CLAUDE.md`** files at `~/.claude/CLAUDE.md` and `<project>/.claude/CLAUDE.md` (or `<project>/CLAUDE.md`) are all auto-discovered and **concatenated** into context. Project-level content appears after user-level content.
- **`paths` globs** in skill frontmatter (e.g. `paths: "*.py"` in `/python`) match against the *current project's* CWD, not the homedir. User-level skills with `paths` still auto-trigger correctly per project.

## Precedence between skills (rule conflicts)

When rules conflict:

- **Project skills win over external reference rules.** Example: `python/python-sast.md` allows methods up to 200 lines; `/code-quality` requires ≤ 30. The 30-line rule wins. SAST is a floor, not a ceiling.
- **`/architecture-invariants`** is the highest internal precedence — invariants override style/quality rules when they conflict. (They rarely do, since invariants are about structure and the others are about local style.)
- **`/verify-claims`** is independent — it governs how the agent talks about its own claims, not how it writes code, so it does not conflict with the others.

## Background reading

- **`story/STORY.md`** — 10 thematic chapters on *why* this kit looks the way it does. Patterns drawn from a real project's evolution; each chapter is a fix for a problem that actually happened.
- **`plan/create-claude-md-plan.md`** — staged plan for building project-specific customization on top of the user-level install. Hand it to a Claude Code session and say "execute this plan".
