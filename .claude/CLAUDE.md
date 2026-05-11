# Claude Instructions

This project organizes Claude's working knowledge as **skills** under `.claude/skills/`. Skills load on demand: most auto-trigger from their `description`, `when_to_use`, and `paths` frontmatter (you do not type them); the three workflow skills can also be invoked explicitly by typing `/name`.

## Cross-cutting skills (any language)

| Skill | How invoked | When relevant |
|---|---|---|
| `verify-claims` | auto | Before stating LLM behavior or hard guarantees; enforces reality-filter labels. |
| `architecture-invariants` | auto | When designing or reviewing changes that touch core architecture. **Template — replace the placeholder content with the current project's invariants before applying.** |
| `/plan-feature` | auto + `/` | When planning a new component or laying out a feature. Skeleton-first, DoD, reviewer dispatch. |
| `code-quality` | auto | Universal block-level engineering rules — DRY, ≤30-line units, max nesting 2, single responsibility, secrets via env vars. |
| `oop-design` | auto | Class-based design rules — composition over inheritance, CQRS, dispatch dicts. Pair with class-based language skills. |
| `test-discipline` | auto | Testing philosophy — happy + error pair, boundary values, 100% coverage, three-tier markers. |
| `/commit-changes` | auto + `/` | Authoring git commit messages. Verbose body, prefix conventions, ≤72-char subject. |
| `/context-index` | auto + `/` | Configure the auto-regenerated `CONTEXT.md` for projects with multiple long source docs. Describes project-level tooling; not self-contained at user level. |
| `macos-environment` | auto | macOS gotchas — wrap long-running processes in `caffeinate -i` to prevent idle-sleep TCP severance. |

## Language bundles

| Skill | How invoked | Pair with |
|---|---|---|
| `python` | auto on `*.py`, `.python-version` | `/code-quality`, `/oop-design`, `/test-discipline`, `/commit-changes`. Bundles `python-sast.md` (Datadog rules, auto-generated). |
| `bash` | auto on `*.sh`, `*.bash` | `/code-quality`, `/commit-changes`. Bundles `bash-sast.md`. Stub — non-SAST content pending. |
| `go` | auto on `*.go` | `/code-quality`, `/test-discipline`, `/commit-changes`. Bundles `go-sast.md`. Stub — non-SAST content pending. |
| `ansible` | auto on description | `/code-quality`. |
| `terraform` | auto on `*.tf`, `*.tfvars` | `/code-quality`. |

## How this is organized

- **Cross-cutting skills** are split per task so a session loads only what's relevant (`/test-discipline` without `/python`, etc.). Each focuses on language-agnostic principles.
- **Language bundles** stay cohesive — a Python session typically wants style + tooling + testing + idioms together, so they ship as one skill.
- **Long auto-generated reference data** (e.g. SAST tables) ships *inside* the skill that uses it (e.g. `.claude/skills/python/python-sast.md`), so install is a single directory copy and each skill is self-contained.
- **`auto` vs `auto + /`** — `auto` means the skill has `user-invocable: false`; Claude invokes it automatically when its frontmatter matches the context, but users cannot type it. `auto + /` means the skill is also user-invokable: the three workflow skills (`/plan-feature`, `/commit-changes`, `/context-index`).
