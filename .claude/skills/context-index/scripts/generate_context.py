#!/usr/bin/env python3
"""
Context Generator
=================
Parses N source markdown files and produces a compressed CONTEXT.md
that Claude can use as a parsing-index entry point — instead of
re-reading every source document each session.

Usage:
    python generate_context.py [--source-dir ./] [--output CONTEXT.md]

Re-run after every change to a source document.
"""

import argparse
import hashlib
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

# ─── Configuration ──────────────────────────────────────

# CONFIGURE-HERE:
# List your source markdown files as (relative_path, short_description) tuples.
# `relative_path` is relative to --source-dir.
# Example:
#   ("design/ARCHITECTURE.md", "system architecture overview"),
#   ("guide/GLOSSARY.md", "domain term definitions"),
SOURCE_FILES: list[tuple[str, str]] = []

# Patterns for structure extraction
HEADING_RE = re.compile(r"^(#{1,4})\s+(.+)$", re.MULTILINE)
PARAM_TABLE_RE = re.compile(
    r"\|\s*`([a-z_][a-z0-9_]*(?:\s*\([^)]*\))?)`\s*\|\s*([^|]+)\|\s*([^|]+)\|",
    re.IGNORECASE,
)
CODE_BLOCK_RE = re.compile(r"^```(\w*)\n(.*?)^```", re.MULTILINE | re.DOTALL)
# CONFIGURE-HERE:
# Pattern for detecting cross-document references. The default below recognizes
# numeric section references ("Section 4.2", "§4.2") and may need extending if
# your docs link by document name. To match document names, append an alternation
# group like `|(YOURDOC|OTHERDOC)\.md\s*(?:§|Section)?\s*(\d+)?`.
CROSS_REF_RE = re.compile(
    r"(?:see|cf\.|Section|§)\s*"
    r"(\d+(?:\.\d+)?)",
    re.IGNORECASE,
)
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")

# ─── Helpers ─────────────────────────────────────────────────────────────────


def file_hash(path: Path) -> str:
    """SHA-256 of the source file (for staleness detection)."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def extract_headings(content: str) -> list[dict]:
    """Extract every heading with its line number and depth."""
    headings = []
    for i, line in enumerate(content.splitlines(), 1):
        m = HEADING_RE.match(line)
        if m:
            headings.append(
                {
                    "level": len(m.group(1)),
                    "title": m.group(2).strip(),
                    "line": i,
                }
            )
    return headings


def extract_section_number(title: str) -> str | None:
    """Extract a numeric section prefix from titles like "4. Architecture"."""
    m = re.match(r"^(\d+(?:\.\d+)?)\b", title)
    return m.group(1) if m else None


def extract_definitions(content: str) -> list[dict]:
    """Find key definitions (bolded terms followed by an explanation)."""
    defs = []
    # Pattern: **Term:** explanation
    for m in re.finditer(
        r"\*\*([^*]+?)(?:\s*\([^)]*\))?\s*:\*\*\s*(.+?)(?:\n|$)", content
    ):
        term = m.group(1).strip()
        desc = m.group(2).strip()[:120]  # Truncate
        if len(term) < 60:  # Skip full sentences
            defs.append({"term": term, "desc": desc})
    return defs


def extract_parameters(content: str) -> list[dict]:
    """Extract parameters from markdown tables."""
    params = []
    # Only tables whose first column wraps a parameter name in backticks
    # (filtering applied below)
    for m in PARAM_TABLE_RE.finditer(content):
        name = m.group(1).strip().strip("`")
        value = m.group(2).strip()
        usage = m.group(3).strip()
        # CONFIGURE-HERE:
        # Add table-header words from your docs that the parameter extractor
        # should ignore (e.g. column titles wrapped in backticks). Lower-cased.
        skip_names: set[str] = set()
        if name.lower() in skip_names:
            continue
        if re.match(r"^-+$", value):
            continue
        # Only keep rows with recognizable values (numbers, configurable flags, enum values)
        if not re.search(
            r"\d|Konfigurierbar|true|false|open|closed|\{|\(", value, re.IGNORECASE
        ):
            continue
        params.append({"name": name, "value": value, "usage": usage[:80]})
    return params


def extract_cross_references(content: str, source_file: str) -> list[dict]:
    """Find cross-references between documents."""
    refs = []
    for m in CROSS_REF_RE.finditer(content):
        # group(1): numeric section reference (e.g. "4.2")
        # group(2): document name — only present when CROSS_REF_RE is extended
        #           with a named-document alternation (see CONFIGURE-HERE above)
        section = m.group(1) if m.lastindex and m.lastindex >= 1 else None
        target_file = m.group(2) if m.lastindex and m.lastindex >= 2 else None
        if target_file:
            refs.append(
                {
                    "from": source_file,
                    "to": f"{target_file}.md",
                    "section": section,
                    "context": content[max(0, m.start() - 30) : m.end() + 30]
                    .replace("\n", " ")
                    .strip(),
                }
            )
    return refs


def extract_code_signatures(content: str) -> list[dict]:
    """Extract function/class names from fenced code blocks."""
    sigs = []
    for m in CODE_BLOCK_RE.finditer(content):
        lang = m.group(1)
        code = m.group(2)
        if lang != "python":
            continue
        for func_m in re.finditer(r"(?:def|class)\s+(\w+)", code):
            name = func_m.group(1)
            # Extract the docstring if present
            after = code[func_m.end() :]
            doc_m = re.search(r'"""(.+?)"""', after, re.DOTALL)
            doc = doc_m.group(1).strip().split("\n")[0][:80] if doc_m else ""
            sigs.append({"name": name, "doc": doc, "lang": lang})
    return sigs


def extract_open_questions(content: str) -> list[str]:
    """Find open questions.

    Marked with **Open**, or trailing question marks in titles.
    """
    questions = []
    for m in re.finditer(
        r"^\s*-\s+\*\*(.+?):\*\*\s*(.+?)(?:\n\n|\n-\s)",
        content,
        re.MULTILINE | re.DOTALL,
    ):
        title = m.group(1).strip()
        questions.append(title)
    return questions


def build_concept_index(all_data: dict) -> list[dict]:
    """Build a concept index: where each concept appears across the source files."""
    concepts = []
    # CONFIGURE-HERE:
    # List your project's key concepts as (term, short_description) tuples.
    # The generator searches every source file for each term and records up to
    # three locations (file:line) in the concept index.
    # Example:
    #   ("Event Log", "append-only audit trail of every system interaction"),
    #   ("Reactive Layer", "fast pattern-matching layer; first responder"),
    key_terms: list[tuple[str, str]] = []

    for term, desc in key_terms:
        # Locate the term in every source file
        locations = []
        for fname, data in all_data.items():
            content = data["content"]
            search_term = term.split("(")[0].strip().split("/")[0].strip()
            # Multi-word terms: every word must appear on the line
            search_words = [w.lower() for w in search_term.split() if len(w) > 2]

            def line_matches(line, _words=search_words):
                ll = line.lower()
                return all(w in ll for w in _words)

            for i, line in enumerate(content.splitlines(), 1):
                if line_matches(line) and (
                    line.strip().startswith("#")
                    or line.strip().startswith("**")
                    or line.strip().startswith("- **")
                    or line.strip().startswith("def ")
                    or line.strip().startswith("class ")
                    or line.strip().startswith("| **")
                ):
                    locations.append(f"{fname}:{i}")
                    break
            else:
                # Fallback: use the first substantive mention
                for i, line in enumerate(content.splitlines(), 1):
                    if line_matches(line) and len(line.strip()) > 30:
                        locations.append(f"{fname}:{i}")
                        break
        concepts.append(
            {
                "term": term,
                "desc": desc,
                "locations": locations[:3],  # Cap at 3 locations
            }
        )
    return concepts


# ─── Main generator ──────────────────────────────────────────────────────────


def generate_context(source_dir: Path) -> str:
    """Generate CONTEXT.md from every source file."""

    all_data = {}
    all_params = []
    all_cross_refs = []
    all_code_sigs = []
    file_hashes = {}

    # ── Phase 1: Read every file and extract structures ──
    for fname, description in SOURCE_FILES:
        fpath = source_dir / fname
        if not fpath.exists():
            print(f"  WARNING: {fname} not found, skipping.")
            continue

        content = fpath.read_text(encoding="utf-8")
        headings = extract_headings(content)
        definitions = extract_definitions(content)
        params = (
            extract_parameters(content)
            if not fname.endswith("TESTPROTOKOLLE.md")
            else []
        )
        code_sigs = extract_code_signatures(content)
        cross_refs = extract_cross_references(content, fname)

        all_data[fname] = {
            "content": content,
            "description": description,
            "headings": headings,
            "definitions": definitions,
            "line_count": len(content.splitlines()),
        }
        all_params.extend([(fname, p) for p in params])
        all_cross_refs.extend(cross_refs)
        all_code_sigs.extend([(fname, s) for s in code_sigs])
        file_hashes[fname] = file_hash(fpath)

    # ── Phase 2: Build concept index ──
    concept_index = build_concept_index(all_data)

    # ── Phase 3: Generate output ──
    lines = []
    w = lines.append  # shorthand

    w("# Parsing Context for Claude")
    w("")
    w("> **Auto-generated** from the source documents.")
    w(f"> Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    w("> Re-run `python tools/generate_context.py` after any source-file change.")
    w(">")
    w("> **Purpose:** Hand this document to Claude as the *first* document. It")
    w("> contains the compressed structure of the source corpus, so Claude only")
    w("> needs to load source documents on demand — never the full set up front.")
    w("")

    # ── Source-files table (with content hash) ──
    w("## Source files")
    w("")
    w("| File | Lines | Hash | Description |")
    w("|---|---:|---|---|")
    for fname, desc in SOURCE_FILES:
        if fname in all_data:
            d = all_data[fname]
            w(f"| `{fname}` | {d['line_count']} | `{file_hashes[fname]}` | {desc} |")
    w("")
    w(f"**Total: {sum(d['line_count'] for d in all_data.values())} lines**")
    w("")

    # CONFIGURE-HERE:
    # Replace the architecture quick reference below with a short diagram of
    # your system. This block is emitted verbatim into the top of CONTEXT.md.
    w("## Architecture quick reference")
    w("")
    w("```")
    w("(Replace this block with a short architecture summary of your system.)")
    w("```")
    w("")

    # ── Concept index ──
    w("## Concept index")
    w("")
    w("| Concept | Description | Defined in |")
    w("|---|---|---|")
    for c in concept_index:
        locs = ", ".join(c["locations"]) if c["locations"] else "—"
        w(f"| **{c['term']}** | {c['desc']} | {locs} |")
    w("")

    # ── Document structure (heading hierarchy) ──
    w("## Document structure (headings)")
    w("")
    for fname, _desc in SOURCE_FILES:
        if fname not in all_data:
            continue
        d = all_data[fname]
        w(f"### `{fname}`")
        w("")
        for h in d["headings"]:
            indent = "  " * (h["level"] - 1)
            sec = extract_section_number(h["title"])
            sec_prefix = f"§{sec} " if sec else ""
            w(f"{indent}- {sec_prefix}**{h['title']}** (L{h['line']})")
        w("")

    # ── Code signatures ──
    if all_code_sigs:
        w("## Code signatures (functions and classes)")
        w("")
        w("| Function / class | File | Description |")
        w("|---|---|---|")
        seen = set()
        for fname, sig in all_code_sigs:
            if sig["name"] not in seen:
                seen.add(sig["name"])
                doc = sig["doc"][:70] if sig["doc"] else "—"
                w(f"| `{sig['name']}` | `{fname}` | {doc} |")
        w("")

    # ── Parameter quick reference (compressed) ──
    if all_params:
        w("## Parameter quick reference")
        w("")
        w(f"**{len(all_params)} parameters** across all files.")
        w("")
        w("| Parameter | Value | Source |")
        w("|---|---|---|")
        seen = set()
        for fname, p in all_params:
            if p["name"] not in seen:
                seen.add(p["name"])
                w(f"| `{p['name']}` | {p['value']} | `{fname}` |")
        w("")

    # ── Cross-references ──
    if all_cross_refs:
        w("## Cross-references between documents")
        w("")
        # Deduplicate and group
        ref_map = defaultdict(set)
        for ref in all_cross_refs:
            key = (ref["from"], ref["to"])
            section = ref.get("section", "")
            ref_map[key].add(section)

        for (src, dst), sections in sorted(ref_map.items()):
            secs = ", ".join(f"§{s}" for s in sorted(sections) if s) or "general"
            w(f"- `{src}` → `{dst}` ({secs})")
        w("")

    # ── Staleness detection ──
    w("## Staleness detection")
    w("")
    w("The hashes below represent the state of the source files at generation time.")
    w("If a hash no longer matches, CONTEXT.md is stale and should be regenerated.")
    w("")
    w("```")
    for fname, h in file_hashes.items():
        w(f"{fname}: {h}")
    w("```")
    w("")
    w(f"Generiert: {datetime.now().isoformat()}")
    w("")

    return "\n".join(lines)


# ─── Self-validation ─────────────────────────────────────────────────────────


class ValidationResult:
    def __init__(self):
        self.errors: list[str] = []  # Blocks generation
        self.warnings: list[str] = []  # Generator should be updated
        self.info: list[str] = []  # Informational

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0

    @property
    def needs_update(self) -> bool:
        return len(self.warnings) > 0

    def print(self):
        for e in self.errors:
            print(f"  ✗ ERROR:   {e}")
        for w in self.warnings:
            print(f"  ⚠ WARNING: {w}")
        for i in self.info:
            print(f"  ℹ INFO:    {i}")
        if self.ok and not self.needs_update:
            print("  ✓ Validation passed — generator is up to date")


def validate(source_dir: Path, context_path: Path | None = None) -> ValidationResult:
    """
    Check whether the generator still matches the source files.

    Detects:
    1. New .md files in the directory that are not listed in SOURCE_FILES
    2. Source files listed in SOURCE_FILES that no longer exist
    3. Concept-index entries with no matching locations
    4. Empty sections (no headings, no parameters)
    5. Stale CONTEXT.md (hash mismatch)
    6. New section headings in source files not covered by the concept index
    """
    result = ValidationResult()
    known_files = {fname for fname, _ in SOURCE_FILES}

    # 1. New files in the directory?
    # SOURCE_FILES use subdir-relative paths (e.g. "design/IDEA.md").
    # Scan the known subdirectories for .md files and compare.
    scan_dirs = {"design", "research", "guide"}
    excluded_files = {"generated/CONTEXT.md", "guide/CLAUDE.md"}
    actual_md_files: set[str] = set()
    for subdir in scan_dirs:
        subdir_path = source_dir / subdir
        if subdir_path.is_dir():
            for f in subdir_path.glob("*.md"):
                rel = f"{subdir}/{f.name}"
                if rel not in excluded_files and not f.name.startswith("."):
                    actual_md_files.add(rel)
    unknown = actual_md_files - known_files
    missing = known_files - actual_md_files

    for f in sorted(unknown):
        result.warnings.append(
            f"New file `{f}` found in directory but not in SOURCE_FILES. "
            f"→ Add it to SOURCE_FILES in generate_context.py."
        )
    for f in sorted(missing):
        result.errors.append(f"Source file `{f}` listed in SOURCE_FILES not found.")

    # 2. Check concept index (dry run)
    all_data = {}
    for fname, _desc in SOURCE_FILES:
        fpath = source_dir / fname
        if fpath.exists():
            all_data[fname] = {
                "content": fpath.read_text(encoding="utf-8"),
                "headings": extract_headings(fpath.read_text(encoding="utf-8")),
            }

    concept_index = build_concept_index(all_data)
    orphan_concepts = [c for c in concept_index if not c["locations"]]
    if orphan_concepts:
        for c in orphan_concepts:
            result.warnings.append(
                f"Concept `{c['term']}` has no matching location in the source files. "
                f"→ Update or remove the term from key_terms."
            )

    # 3. New top-level sections not covered by the concept index?
    indexed_terms = {c["term"].lower() for c in concept_index}
    known_structural_sections = {
        "1",
        "2",
        "3",
        "4",
        "5",
        "6",
        "7",
        "8",
        "9",
        "10",
        "11",
        "3.1",
        "3.2",
        "3.3",
        "3.4",
        "3.5",
        "3.6",
        "3.7",
        "3.8",
        "3.9",
    }
    for fname, data in all_data.items():
        for h in data["headings"]:
            sec = extract_section_number(h["title"])
            if sec and h["level"] <= 3 and sec not in known_structural_sections:
                title_lower = h["title"].lower()
                found = any(t in title_lower for t in indexed_terms if len(t) > 4)
                if not found and h["level"] == 2:
                    result.info.append(
                        f'New §{sec} section in `{fname}`: "{h["title"]}" '
                        f"— consider adding it to key_terms."
                    )

    # 4. Check for empty sections
    for fname, data in all_data.items():
        if not data["headings"]:
            result.warnings.append(f"`{fname}` has no recognizable headings.")

    # 5. CONTEXT.md hash check (if it exists)
    if context_path and context_path.exists():
        context_content = context_path.read_text(encoding="utf-8")
        for fname in known_files:
            fpath = source_dir / fname
            if fpath.exists():
                current_hash = file_hash(fpath)
                if current_hash not in context_content:
                    result.warnings.append(
                        f"`{fname}` has changed (hash `{current_hash}` "
                        f"not found in CONTEXT.md). → Regenerate."
                    )

    # 6. Check parameter extraction
    total_params = 0
    for fname, data in all_data.items():
        params = extract_parameters(data["content"])
        total_params += len(params)
    if total_params == 0 and all_data:
        result.warnings.append(
            "No parameters extracted — table format may have changed."
        )

    return result


# ─── CLI ─────────────────────────────────────────────────────────────────────


def main():
    parser = argparse.ArgumentParser(description="Context Generator")
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=Path("."),
        help="Directory containing the source markdown files (default: .).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output file (default: CONTEXT.md inside source-dir/generated/).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help=(
            "Validate only, do not generate."
            " Exit code 1 on warnings, 2 on errors."
        ),
    )
    parser.add_argument(
        "--auto-stage",
        action="store_true",
        help="Automatically run `git add` on CONTEXT.md after generation.",
    )
    args = parser.parse_args()

    source_dir = args.source_dir.resolve()
    output_path = args.output or (source_dir / "generated" / "CONTEXT.md")

    print("Context Generator")
    print(f"  Source:  {source_dir}")

    # Validation (always, even during generation)
    print()
    print("Validation:")
    result = validate(source_dir, output_path if output_path.exists() else None)
    result.print()

    if args.check:
        # Validate only, do not generate
        if not result.ok:
            exit(2)
        elif result.needs_update:
            print()
            print("  → Generator needs updating (see warnings above).")
            print(
                "  → Recommendation: update key_terms/SOURCE_FILES manually."
            )
            exit(1)
        exit(0)

    if not result.ok:
        print()
        print("  ✗ Generation aborted due to errors.")
        exit(2)

    # Generation
    print()
    print("Generation:")
    print(f"  Output:  {output_path}")
    context = generate_context(source_dir)
    output_path.write_text(context, encoding="utf-8")
    line_count = context.count("\n")
    print(f"  ✓ CONTEXT.md generated ({line_count} lines)")

    if args.auto_stage:
        import subprocess

        subprocess.run(
            ["git", "add", str(output_path)], cwd=source_dir, capture_output=True
        )
        print("  ✓ CONTEXT.md added to git staging")


if __name__ == "__main__":
    main()
