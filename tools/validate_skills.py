#!/usr/bin/env python3
"""Validate the structural invariants of the .claude/ skill kit.

Checks:
  1. Every SKILL.md has required frontmatter
     (name, description, when_to_use, user-invocable).
  2. `paths:` when present is a YAML list, not a space-separated string.
  3. Skill `name` matches the directory name.
  4. Every agent file has at minimum `name` and `description`; `name` matches
     the filename stem.
  5. Every backticked `/X` reference (in any SKILL.md, agent file, or
     CLAUDE.md) to a kit skill whose `user-invocable` is `false` is flagged
     — those references should drop the slash.
  6. Every skill in `.claude/skills/` is listed in `.claude/CLAUDE.md` with
     the correct slash form: `/name` for user-invocable skills, bare `name`
     for non-invokable skills.
  7. Every agent in `.claude/agents/` is listed in `.claude/CLAUDE.md`.

Exit code:
  0 — all checks passed.
  2 — at least one check failed (full list printed to stderr).

Pure stdlib; no PyYAML dependency. The frontmatter parser handles the
fields this kit actually uses (scalars, booleans, inline YAML lists).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.resolve()
CLAUDE_DIR = REPO_ROOT / ".claude"
SKILLS_DIR = CLAUDE_DIR / "skills"
AGENTS_DIR = CLAUDE_DIR / "agents"
CLAUDE_MD = CLAUDE_DIR / "CLAUDE.md"

REQUIRED_SKILL_FIELDS = ("name", "description", "when_to_use", "user-invocable")
REQUIRED_AGENT_FIELDS = ("name", "description")
SLASH_REF_RE = re.compile(r"`/([a-z][a-z0-9-]+)`")

FrontMatter = dict[str, object]


def _strip_quotes(s: str) -> str:
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        return s[1:-1]
    return s


def _parse_scalar(value: str) -> object:
    value = value.strip()
    if value in ("true", "True"):
        return True
    if value in ("false", "False"):
        return False
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [_strip_quotes(item.strip()) for item in inner.split(",")]
    return _strip_quotes(value)


def parse_frontmatter(path: Path) -> FrontMatter | None:
    """Extract YAML frontmatter from a markdown file.

    Handles the subset of YAML this kit uses: top-level scalars, booleans,
    and inline lists like `paths: ["*.py", ".python-version"]`. Multi-line
    block-style lists are not supported (the kit doesn't use them).
    """
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end == -1:
        return None
    fm: FrontMatter = {}
    for raw in text[4:end].split("\n"):
        line = raw.rstrip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        fm[key.strip()] = _parse_scalar(value)
    return fm


def rel(path: Path) -> str:
    return str(path.relative_to(REPO_ROOT))


def check_skills(skill_paths: list[Path]) -> tuple[list[str], set[str]]:
    """Validate skill frontmatter. Returns (errors, non_invokable_names)."""
    errors: list[str] = []
    non_invokable: set[str] = set()
    for path in skill_paths:
        fm = parse_frontmatter(path)
        if fm is None:
            errors.append(f"{rel(path)}: missing or unparseable frontmatter")
            continue
        for field in REQUIRED_SKILL_FIELDS:
            if field not in fm:
                errors.append(f"{rel(path)}: missing required field '{field}'")
        if "paths" in fm and not isinstance(fm["paths"], list):
            errors.append(
                f"{rel(path)}: 'paths' must be a YAML list, got "
                f"{type(fm['paths']).__name__} (use inline form like "
                f'`paths: ["*.py", ".python-version"]`)'
            )
        directory_name = path.parent.name
        if fm.get("name") and fm["name"] != directory_name:
            errors.append(
                f"{rel(path)}: name '{fm['name']}' does not match directory "
                f"'{directory_name}'"
            )
        if fm.get("user-invocable") is False:
            non_invokable.add(str(fm.get("name") or directory_name))
    return errors, non_invokable


def check_agents(agent_paths: list[Path]) -> list[str]:
    errors: list[str] = []
    for path in agent_paths:
        fm = parse_frontmatter(path)
        if fm is None:
            errors.append(f"{rel(path)}: missing or unparseable frontmatter")
            continue
        for field in REQUIRED_AGENT_FIELDS:
            if field not in fm:
                errors.append(f"{rel(path)}: missing required field '{field}'")
        if fm.get("name") and fm["name"] != path.stem:
            errors.append(
                f"{rel(path)}: name '{fm['name']}' does not match filename "
                f"'{path.stem}'"
            )
    return errors


def collect_slash_targets() -> list[Path]:
    targets = [CLAUDE_MD] + list(SKILLS_DIR.glob("*/SKILL.md"))
    if AGENTS_DIR.exists():
        targets += list(AGENTS_DIR.glob("*.md"))
    return targets


def check_slash_references(non_invokable: set[str]) -> list[str]:
    errors: list[str] = []
    for path in collect_slash_targets():
        text = path.read_text(encoding="utf-8")
        for match in SLASH_REF_RE.finditer(text):
            name = match.group(1)
            if name in non_invokable:
                errors.append(
                    f"{rel(path)}: `/{name}` references a non-invokable skill "
                    f"(drop the slash; use `{name}`)"
                )
    return errors


def check_claude_md_listings(
    skill_paths: list[Path], agent_paths: list[Path]
) -> list[str]:
    r"""Verify every skill / agent is listed in CLAUDE.md with the right form.

    Invokable skills must appear as ``\`/name\``` (slash-prefixed) in CLAUDE.md;
    non-invokable skills must appear as ``\`name\``` (bare). This catches drift
    when a skill's ``user-invocable`` flips without a matching CLAUDE.md edit.
    """
    errors: list[str] = []
    text = CLAUDE_MD.read_text(encoding="utf-8")
    for path in skill_paths:
        name = path.parent.name
        fm = parse_frontmatter(path)
        if fm is None:
            continue  # frontmatter errors already reported by check_skills
        invocable = fm.get("user-invocable") is True
        bare = f"`{name}`"
        slashed = f"`/{name}`"
        if invocable:
            if slashed not in text:
                errors.append(
                    f"CLAUDE.md: invokable skill '{name}' should be listed as "
                    f"`/{name}` (with leading slash) but no such reference found"
                )
        else:
            if bare not in text:
                errors.append(f"CLAUDE.md: skill '{name}' is not listed")
            # `/name` references for non-invokable skills are caught by
            # check_slash_references; no duplicate check needed here.
    for path in agent_paths:
        name = path.stem
        if f"`{name}`" not in text:
            errors.append(f"CLAUDE.md: agent '{name}' is not listed")
    return errors


def main() -> int:
    if not CLAUDE_MD.exists():
        print(f"error: {rel(CLAUDE_MD)} not found", file=sys.stderr)
        return 2

    skill_paths = sorted(SKILLS_DIR.glob("*/SKILL.md"))
    agent_paths = (
        sorted(AGENTS_DIR.glob("*.md")) if AGENTS_DIR.exists() else []
    )

    errors: list[str] = []
    skill_errors, non_invokable = check_skills(skill_paths)
    errors += skill_errors
    errors += check_agents(agent_paths)
    errors += check_slash_references(non_invokable)
    errors += check_claude_md_listings(skill_paths, agent_paths)

    if errors:
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        print(
            f"\n✗ validate_skills: {len(errors)} issue(s) found.",
            file=sys.stderr,
        )
        return 2

    print(
        f"✓ validate_skills: {len(skill_paths)} skills, "
        f"{len(agent_paths)} agents — all clean."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
