# Tools

Kit-level scripts that sit at the top of the repo. Skill-specific runtime scripts live inside the owning skill's `scripts/` directory (e.g. `.claude/skills/context-index/scripts/`), not here.

| Script | Purpose |
|---|---|
| `extract_sast_rules.py` | Scrape Datadog SAST rules into the relevant skill folder (`python-sast.md`, `bash-sast.md`, `go-sast.md`). Default `--language` is `python`; use `--language all` to write all three files in one scrape. Kit-build tool — not invoked at session time. |
| `validate_skills.py` | Enforce the kit's structural invariants — required frontmatter, valid `paths:` lists, slash-vs-no-slash cross-references, every skill/agent listed in CLAUDE.md. Exits 0 (clean) or 2 (errors). Pure stdlib — no dependencies. |
| `pre-commit` | Composite git hook. Runs `validate_skills.py`, then delegates to `.claude/skills/context-index/scripts/pre-commit` (if the context-index skill is installed in the repo). |

## Setup order (project using the kit)

1. **Decide which source docs to track.** Long-form documents (architecture notes, glossaries, research notes) Claude should reference efficiently across sessions. Keep the list short — 3 to 8 files is typical.

2. **Edit `.claude/skills/context-index/scripts/generate_context.py`.** Replace each `# CONFIGURE-HERE:` block:
   - `SOURCE_FILES` — your tracked docs as `(relative_path, short_description)` tuples
   - `key_terms` — concepts you want indexed across the corpus
   - `skip_names` — table-header words the parameter extractor should ignore
   - `CROSS_REF_RE` — extend the regex if your docs link by document name
   - The architecture summary block — paste a short diagram of your system

3. **Edit `.claude/skills/context-index/scripts/pre-commit`.** Replace the `SOURCE_FILES=""` line with the same paths as above (space-separated). Keep this list in sync with `SOURCE_FILES` inside `generate_context.py`.

4. **Install the kit composite hook.**

   ```bash
   cp tools/pre-commit .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
   ```

5. **(Optional) Regenerate the SAST reference.**

   ```bash
   pip install playwright && playwright install chromium

   # One language at a time:
   python tools/extract_sast_rules.py                       # Python (default)
   python tools/extract_sast_rules.py --language bash       # Bash
   python tools/extract_sast_rules.py --language go         # Go

   # Or scrape once and write all three skill files:
   python tools/extract_sast_rules.py --language all
   ```

   This takes a few minutes per language (the script scrapes every rule detail page from Datadog's docs).

## Verifying installation

```bash
# 1. Validate the kit's structural invariants
python tools/validate_skills.py

# 2. Validate the generator's view of your source corpus
python .claude/skills/context-index/scripts/generate_context.py --check --source-dir docs

# 3. Make a trivial edit to one of your tracked source files and stage it
git add docs/<your-tracked-doc>.md

# 4. Commit; the composite hook should run the validator, then regenerate CONTEXT.md and stage it
git commit -m "test: trigger hook"

# 5. Confirm CONTEXT.md was included in the commit
git show --stat HEAD | grep CONTEXT.md
```

If step 5 shows `CONTEXT.md` was modified, the hook is working.

## Config-driven evolution

Once you have more than a handful of `SOURCE_FILES`, `key_terms`, or `skip_names` entries, consider extracting them into a sibling `context_config.yaml` (or `.toml`) and having `generate_context.py` read it. The split keeps the script generic and the configuration project-local — and it makes diffs of "what's tracked" much easier to review than diffs of Python literal lists.

A minimal evolution path:

1. Add `import yaml` (or `tomllib`) at the top of `generate_context.py`.
2. Add a function `load_config(path: Path) -> dict` that reads the file.
3. At module load (or inside `main()`), populate `SOURCE_FILES`, `key_terms`, `skip_names` from the config.
4. Mirror the same loading in `.claude/skills/context-index/scripts/pre-commit` so the two stay in sync without duplication.

This is optional. Editing the script directly is fine for small projects.
