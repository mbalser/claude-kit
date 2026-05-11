#!/usr/bin/env python3
"""Extract SAST rules from Datadog for multiple languages.

Generates a Claude-readable markdown reference per language.

Fetches the listing page + every rule detail page via headless Chromium,
parses everything in memory, and writes one markdown file per language.

Requires: pip install playwright && playwright install chromium

Design decisions
----------------
- **Headless browser required**: The Datadog docs page is JavaScript-rendered.
  A plain HTTP fetch returns only the JS bundle, not the rule data.  Playwright
  with Chromium renders the page and gives us the full DOM in memory.
- **No files stored during scraping**: Everything (listing HTML, detail HTML) is
  held in memory only.  The output markdown file(s) are the only disk writes.
- **One language per output file**: Each supported language ("python", "bash",
  "go") has its own ``LanguageConfig`` describing ruleset prefix, output path,
  markdown code-fence language, header text, default rulesets, and curated
  ``detailed_rules``.  Selecting ``--language all`` scrapes once and writes
  every language's file.
- **Two-tier output format (compact table + detailed blocks)**: Most rules have
  self-explanatory names ("do not use bare except") that need no code examples.
  Only rules in ``LanguageConfig.detailed_rules`` get the full treatment
  (description + bad/good code).  This saves ~57% of tokens vs showing every
  rule with examples.  Python's curated list lives in ``_PYTHON_DETAILED_RULES``;
  Bash and Go start empty and can be curated later by inspecting the generated
  files and adding ambiguous rule IDs to ``_BASH_DETAILED_RULES`` /
  ``_GO_DETAILED_RULES``.
- **Code examples capped at 12 lines**: Some Datadog examples repeat the same
  pattern 5× with minor variations.  The first occurrence conveys the pattern;
  the rest waste tokens.  ``_MAX_EXAMPLE_LINES`` truncates with a comment.
- **HTML entity decoding**: Detail pages embed ``&lt;``/``&gt;`` in code blocks
  (from Datadog's HTML rendering).  ``_decode_entities()`` converts them back to
  ``<``/``>`` so code examples are valid source.
- **Single-file script, stdlib + playwright only**: No requests, no
  BeautifulSoup — the stdlib ``html.parser`` + regex is sufficient for the
  structured ``data-info`` attributes and the h2-delimited detail pages.
- **``--test`` smoke-test mode**: Fetching all detail pages takes minutes.
  ``--test N`` fetches the listing + N random detail pages, validates that
  parsing works (fields present, description extracted, code examples found),
  and exits with 0/1.  Use during development to verify changes quickly
  without a full run.

Usage:
    # Default: fetch live, write .claude/skills/python/python-sast.md
    python extract_sast_rules.py

    # Pick a language
    python extract_sast_rules.py --language bash
    python extract_sast_rules.py --language go

    # All languages in one scrape
    python extract_sast_rules.py --language all

    # Custom output path (single language only)
    python extract_sast_rules.py --language go -o my-go-rules.md

    # Only specific rulesets within a language
    python extract_sast_rules.py --language python --ruleset python-security

    # All rulesets for the selected language (incl. framework-specific)
    python extract_sast_rules.py --language python --ruleset all

    # Read listing from a local HTML file (still fetches detail pages)
    python extract_sast_rules.py --html "SAST Rules.html"

    # Skip detail-page fetching (faster, names only)
    python extract_sast_rules.py --no-details

    # Smoke test: fetch listing + 5 random detail pages, validate, no file output
    python extract_sast_rules.py --test

    # Smoke test with custom sample size
    python extract_sast_rules.py --test 3
"""

from __future__ import annotations

import argparse
import random
import re
import sys
import time
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

_PAGE_URL = (
    "https://docs.datadoghq.com"
    "/security/code_security/static_analysis/static_analysis_rules"
)


# ── Data model ──────────────────────────────────────────────────────────────


@dataclass
class RuleDetail:
    description: str = ""
    non_compliant: str = ""
    compliant: str = ""


@dataclass
class Rule:
    rule_id: str
    name: str
    ruleset: str
    language: str
    category: str
    severity: str
    short_description: str
    url: str
    detail: RuleDetail = field(default_factory=RuleDetail)


@dataclass
class Ruleset:
    ruleset_id: str
    description: str
    rules: list[Rule] = field(default_factory=list)


# ── Per-language configuration ─────────────────────────────────────────────


@dataclass(frozen=True)
class LanguageConfig:
    """Knobs that vary per language.

    ``default_rulesets`` is the curated subset emitted by ``--ruleset default``.
    When ``None``, all rulesets matching ``ruleset_prefix`` are included
    (useful for languages where curation has not happened yet).

    ``detailed_rules`` is the set of rule IDs that get the full description +
    Bad/Good block.  Every other rule renders as a one-liner in the compact
    table.  Start empty for new languages and curate after eyeballing the
    generated file.
    """

    key: str
    display_name: str
    code_fence_lang: str
    ruleset_prefix: str
    default_output: str
    default_rulesets: frozenset[str] | None
    detailed_rules: frozenset[str]


# Rules where the name alone is NOT enough — the description or code examples
# add essential context that Claude needs to apply the rule correctly.
_PYTHON_DETAILED_RULES: frozenset[str] = frozenset({
    # Name is vague — need description to explain what "sanitization" means
    "os-spawn",
    "os-system",
    "asyncio-subprocess-create-shell",
    "asyncio-subprocess-exec",
    # Compliant pattern is non-obvious
    "os-environ-no-assign",  # use os.environ.clear() not assignment
    "request-verify",  # verify=True on requests
    "requests-timeout",  # always pass timeout= to requests
    "xxe-injection",  # defusedxml or disable entities
    "subprocess-shell-true",  # shell=True is the issue
    "jinja-autoescape",  # autoescape=True
    "insecure-ssl-protocols",  # which protocols are insecure
    "insecure-hash-functions",  # which hash functions are insecure
    "insecure-jwt",  # verify JWT signatures
    "mktemp",  # use tempfile.mkstemp not mktemp
    "ssl-unverified-context",  # don't disable cert verification
    "ruamel-unsafe-yaml",  # which loader to use
    # Name is ambiguous — example clarifies what's meant
    "equal-basic-types",  # comparing str == int etc.
    "no-equal-unary",  # =+ vs += confusion
    "method-hidden",  # attribute shadows method
    "comparison-constant-left",  # put variable on left, not constant
    "generic-exception-last",  # ordering of except clauses
    "if-return-no-else",  # early return makes else redundant
    "ambiguous-variable-name",  # l, O, I look like 1, 0
    "ambiguous-function-name",  # same font-confusion issue
    "ambiguous-class-name",  # same font-confusion issue
    "init-no-return-value",  # __init__ must not return a value
    "return-bytes-not-string",  # __bytes__ must return bytes
    # Security rules where the fix pattern matters
    "html-string-from-parameters",  # f-string HTML injection
    "variable-sql-statement-injection",  # parameterized queries
    "sql-server-security-credentials",  # use env vars
    "aws-boto-credentials",  # use env vars not hardcoded
    "deserialize-untrusted-data",  # which functions are unsafe
    "no-compile",  # compile() is dangerous
    "no-exec",  # exec() is dangerous
    "avoid-random",  # use secrets not random
    # Code style where the expected convention needs an example
    "function-naming",  # snake_case specifics
    "class-name",  # PascalCase specifics
    "max-function-lines",  # what's the limit
    "max-class-lines",  # what's the limit
})

# Bash and Go: not curated yet — every rule renders as a compact table row.
# After running the scraper, inspect the output and add any rule IDs whose
# name alone is too vague to apply correctly.
_BASH_DETAILED_RULES: frozenset[str] = frozenset()
_GO_DETAILED_RULES: frozenset[str] = frozenset()


_LANGUAGES: dict[str, LanguageConfig] = {
    "python": LanguageConfig(
        key="python",
        display_name="Python",
        code_fence_lang="python",
        ruleset_prefix="python-",
        default_output=".claude/skills/python/python-sast.md",
        default_rulesets=frozenset({
            "python-best-practices",
            "python-code-style",
            "python-security",
        }),
        detailed_rules=_PYTHON_DETAILED_RULES,
    ),
    "bash": LanguageConfig(
        key="bash",
        display_name="Bash",
        code_fence_lang="bash",
        ruleset_prefix="bash-",
        default_output=".claude/skills/bash/bash-sast.md",
        default_rulesets=None,  # not curated yet → include all bash-* rulesets
        detailed_rules=_BASH_DETAILED_RULES,
    ),
    "go": LanguageConfig(
        key="go",
        display_name="Go",
        code_fence_lang="go",
        ruleset_prefix="go-",
        default_output=".claude/skills/go/go-sast.md",
        default_rulesets=None,  # not curated yet → include all go-* rulesets
        detailed_rules=_GO_DETAILED_RULES,
    ),
}


# ── Listing-page HTML parser ───────────────────────────────────────────────

_DATA_INFO_RE = re.compile(
    r"^(?P<lang>[^,]+),(?P<cat>[^,]+),(?P<sev>[^;]+)"
    r";(?P<rule_id>[^;]+)"
    r";(?P<ruleset_desc>[^;]*)"
    r";(?P<short_desc>[^;]*)"
    r";(?P<ruleset_id>[^;]+)"
    r";(?P<rule_name>.+)$",
    re.DOTALL,
)


class _RuleHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rulesets: dict[str, Ruleset] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_dict: dict[str, str] = {k: (v or "") for k, v in attrs}
        if tag == "div" and "data-info" in attr_dict:
            self._parse_rule(attr_dict)

    def _parse_rule(self, attr_dict: dict[str, str]) -> None:
        info = " ".join(attr_dict.get("data-info", "").split())
        m = _DATA_INFO_RE.match(info)
        if not m:
            return

        ruleset_id = m.group("ruleset_id").strip()
        rule_id = m.group("rule_id").strip()
        rule_name = attr_dict.get("data-name", m.group("rule_name")).strip()

        if ruleset_id not in self.rulesets:
            self.rulesets[ruleset_id] = Ruleset(
                ruleset_id=ruleset_id,
                description=m.group("ruleset_desc").strip(),
            )

        self.rulesets[ruleset_id].rules.append(
            Rule(
                rule_id=rule_id,
                name=rule_name,
                ruleset=ruleset_id,
                language=m.group("lang").strip(),
                category=m.group("cat").strip(),
                severity=m.group("sev").strip(),
                short_description=m.group("short_desc").strip(),
                url=f"{_PAGE_URL}/{ruleset_id}/{rule_id}/",
            )
        )


def _parse_listing_html(html: str) -> dict[str, Ruleset]:
    parser = _RuleHTMLParser()
    parser.feed(html)
    return parser.rulesets


# ── Detail-page parser ─────────────────────────────────────────────────────

_TAG_RE = re.compile(r"<[^>]+>")
_HTML_ENTITIES = {
    "&lt;": "<",
    "&gt;": ">",
    "&amp;": "&",
    "&quot;": '"',
    "&#39;": "'",
    "&apos;": "'",
    "&nbsp;": " ",
}
_ENTITY_RE = re.compile(r"&(?:#\d+|#x[0-9a-fA-F]+|[a-zA-Z]+);")


def _decode_entities(text: str) -> str:
    def _replace(m: re.Match[str]) -> str:
        entity = m.group(0)
        if entity in _HTML_ENTITIES:
            return _HTML_ENTITIES[entity]
        if entity.startswith("&#x"):
            return chr(int(entity[3:-1], 16))
        if entity.startswith("&#"):
            return chr(int(entity[2:-1]))
        return entity

    return _ENTITY_RE.sub(_replace, text)


def _strip_tags(html: str) -> str:
    text = _decode_entities(_TAG_RE.sub("", html))
    return "\n".join(line for line in text.splitlines() if line.strip())


def _extract_detail(html: str) -> RuleDetail:
    """Extract description, non-compliant code, and compliant code from a
    rendered rule detail page."""
    detail = RuleDetail()

    # Find h2 section boundaries
    h2s = list(re.finditer(r'<h2[^>]*id="([^"]+)"[^>]*>', html))
    sections: dict[str, tuple[int, int]] = {}
    for idx, h2 in enumerate(h2s):
        end = h2s[idx + 1].start() if idx + 1 < len(h2s) else len(html)
        sections[h2.group(1)] = (h2.end(), end)

    # Description text
    if "description" in sections:
        start, end = sections["description"]
        desc_html = html[start:end]
        # Take the first <p>...</p> block(s)
        paragraphs = re.findall(r"<p>(.*?)</p>", desc_html, re.DOTALL)
        detail.description = _strip_tags(" ".join(paragraphs))

    # Code examples — extract <code> block content
    def _extract_code(section_key: str) -> str:
        if section_key not in sections:
            return ""
        start, end = sections[section_key]
        block = html[start:end]
        m = re.search(r"<code[^>]*>(.*?)</code>", block, re.DOTALL)
        if not m:
            return ""
        return _strip_tags(m.group(1))

    detail.non_compliant = _extract_code("non-compliant-code-examples")
    detail.compliant = _extract_code("compliant-code-examples")

    return detail


# ── Browser interaction ────────────────────────────────────────────────────


def _ensure_playwright() -> None:
    try:
        import playwright.sync_api  # noqa: F401
    except ImportError:
        print(
            "Error: playwright is required.\n"
            "  pip install playwright && playwright install chromium",
            file=sys.stderr,
        )
        sys.exit(1)


def _fetch_listing() -> str:
    from playwright.sync_api import sync_playwright

    print("Fetching listing page...", file=sys.stderr, flush=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(_PAGE_URL, wait_until="networkidle")
        page.wait_for_selector("div.item[data-info]", timeout=30_000)
        html = page.content()
        browser.close()
    return html


def _fetch_details(rules: list[Rule]) -> None:
    from playwright.sync_api import sync_playwright

    total = len(rules)
    print(f"Fetching details for {total} rules...", file=sys.stderr, flush=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page()
        for i, rule in enumerate(rules, 1):
            print(
                f"  [{i}/{total}] {rule.ruleset}/{rule.rule_id}...",
                end="",
                file=sys.stderr,
                flush=True,
            )
            try:
                page.goto(rule.url, wait_until="networkidle", timeout=15_000)
                time.sleep(1)
                html = page.content()
                rule.detail = _extract_detail(html)
                has_code = bool(rule.detail.non_compliant or rule.detail.compliant)
                print(f" ok ({'with' if has_code else 'no'} examples)", file=sys.stderr)
            except Exception as exc:
                print(f" failed ({exc})", file=sys.stderr)
            time.sleep(0.2)
        browser.close()


# ── Markdown generator ─────────────────────────────────────────────────────

_SEVERITY_ORDER = {"Error": 0, "Warning": 1, "Notice": 2, "Info": 3}


def _sorted_rules(rules: list[Rule]) -> list[Rule]:
    return sorted(
        rules,
        key=lambda r: (_SEVERITY_ORDER.get(r.severity, 99), r.name.lower()),
    )


def _short_ruleset(ruleset_id: str, lang: LanguageConfig) -> str:
    if ruleset_id.startswith(lang.ruleset_prefix):
        return ruleset_id[len(lang.ruleset_prefix) :]
    return ruleset_id


def _is_detailed(rule: Rule, lang: LanguageConfig) -> bool:
    return rule.rule_id in lang.detailed_rules


def _render_compact_table(rules: list[Rule], lang: LanguageConfig) -> list[str]:
    lines: list[str] = []
    lines.append("| Ruleset | ID | Rule |")
    lines.append("|---------|-----|------|")
    for r in rules:
        rs = _short_ruleset(r.ruleset, lang)
        desc = r.detail.description if r.detail.description else ""
        if desc and desc.lower().strip(".") != r.name.lower().strip("."):
            text = f"{r.name}. {desc}"
        else:
            text = r.name
        lines.append(f"| {rs} | `{r.rule_id}` | {text} |")
    lines.append("")
    return lines


_MAX_EXAMPLE_LINES = 12


def _trim_code(code: str, comment_prefix: str) -> str:
    code_lines = code.splitlines()
    if len(code_lines) <= _MAX_EXAMPLE_LINES:
        return code
    return "\n".join(code_lines[:_MAX_EXAMPLE_LINES]) + f"\n{comment_prefix} ..."


def _comment_prefix(lang: LanguageConfig) -> str:
    """Single-line comment prefix for the language's truncation marker."""
    if lang.code_fence_lang == "go":
        return "//"
    return "#"


def _render_detailed_block(rule: Rule, lang: LanguageConfig) -> list[str]:
    lines: list[str] = []
    rs_short = _short_ruleset(rule.ruleset, lang)
    lines.append(f"#### `{rule.rule_id}` ({rs_short}) — {rule.name}")
    lines.append("")

    if rule.detail.description:
        lines.append(rule.detail.description)
        lines.append("")

    fence = lang.code_fence_lang
    cprefix = _comment_prefix(lang)

    if rule.detail.non_compliant:
        lines.append("Bad:")
        lines.append(f"```{fence}")
        lines.append(_trim_code(rule.detail.non_compliant, cprefix))
        lines.append("```")
        lines.append("")

    if rule.detail.compliant:
        lines.append("Good:")
        lines.append(f"```{fence}")
        lines.append(_trim_code(rule.detail.compliant, cprefix))
        lines.append("```")
        lines.append("")

    return lines


def generate_markdown(
    rulesets: dict[str, Ruleset],
    lang: LanguageConfig,
) -> str:
    lines: list[str] = []

    lines.append(f"# {lang.display_name} SAST Rules (Datadog Static Analysis)")
    lines.append("")
    lines.append(
        f"Auto-generated. Follow these rules when writing {lang.display_name} code."
    )
    lines.append(f"Source: <{_PAGE_URL}>")
    lines.append("")

    all_rules = _sorted_rules([r for rs in rulesets.values() for r in rs.rules])
    by_severity: dict[str, list[Rule]] = {}
    for r in all_rules:
        by_severity.setdefault(r.severity, []).append(r)

    for sev in ["Error", "Warning", "Notice", "Info"]:
        rules = by_severity.get(sev, [])
        if not rules:
            continue

        compact = [r for r in rules if not _is_detailed(r, lang)]
        detailed = [r for r in rules if _is_detailed(r, lang)]

        lines.append(f"## {sev} ({len(rules)} rules)")
        lines.append("")

        if compact:
            lines.extend(_render_compact_table(compact, lang))

        if detailed:
            lines.append("### Detailed rules")
            lines.append("")
            for rule in detailed:
                lines.extend(_render_detailed_block(rule, lang))

    total = len(all_rules)
    rs_names = sorted(rulesets.keys())
    lines.append("---")
    lines.append(f"{total} rules from: {', '.join(rs_names)}")

    return "\n".join(lines)


# ── Ruleset filtering ──────────────────────────────────────────────────────


def _rulesets_for_language(
    rulesets: dict[str, Ruleset],
    lang: LanguageConfig,
) -> dict[str, Ruleset]:
    """All rulesets whose ID starts with the language's prefix."""
    return {k: v for k, v in rulesets.items() if k.startswith(lang.ruleset_prefix)}


def _filter_rulesets(
    rulesets: dict[str, Ruleset],
    lang: LanguageConfig,
    ruleset_filter: str,
) -> dict[str, Ruleset]:
    """Apply --ruleset filter, scoped to the selected language."""
    lang_rulesets = _rulesets_for_language(rulesets, lang)

    if ruleset_filter == "all":
        return lang_rulesets

    if ruleset_filter == "default":
        if lang.default_rulesets is None:
            return lang_rulesets
        return {k: v for k, v in lang_rulesets.items() if k in lang.default_rulesets}

    # Specific ruleset ID
    if ruleset_filter in lang_rulesets:
        return {ruleset_filter: lang_rulesets[ruleset_filter]}

    return {}


# ── Smoke test ─────────────────────────────────────────────────────────────


def _run_test(
    rulesets: dict[str, Ruleset],
    lang: LanguageConfig,
    *,
    sample_size: int,
) -> int:
    """Smoke-test: validate listing parse + a random sample of detail pages."""
    all_rules = [r for rs in rulesets.values() for r in rs.rules]
    total = len(all_rules)
    errors: list[str] = []
    out = sys.stderr

    print(f"\n{'=' * 60}", file=out)
    print(f"  SMOKE TEST — {lang.display_name}", file=out)
    print(f"{'=' * 60}\n", file=out)

    msg = f"[1/4] Listing parse: {total} rules across {len(rulesets)} rulesets"
    print(msg, file=out)
    if total == 0:
        errors.append("Listing parse returned 0 rules")

    missing_fields = 0
    for r in all_rules:
        for field_name in ("rule_id", "name", "ruleset", "severity", "url"):
            if not getattr(r, field_name):
                missing_fields += 1
                errors.append(f"Rule missing {field_name}: {r}")
    fv = "ok" if missing_fields == 0 else f"{missing_fields} missing"
    print(f"[2/4] Field validation: {fv}", file=out)

    valid_sevs = {"Error", "Warning", "Notice", "Info"}
    bad_sevs = [r for r in all_rules if r.severity not in valid_sevs]
    if bad_sevs:
        errors.append(f"Invalid severities: {[r.severity for r in bad_sevs]}")
    sv = "ok" if not bad_sevs else f"{len(bad_sevs)} invalid"
    print(f"[3/4] Severity values: {sv}", file=out)

    n = min(sample_size, total)
    if n > 0:
        sample = random.sample(all_rules, k=n)
        print(f"[4/4] Detail fetch: sampling {n}/{total} rules...", file=out)
        _fetch_details(sample)

        for r in sample:
            d = r.detail
            has_desc = bool(d.description)
            has_code = bool(d.non_compliant or d.compliant)
            if has_desc and has_code:
                status = "ok"
            elif has_desc:
                status = "ok (desc only, no code)"
            else:
                status = "EMPTY"
                errors.append(f"No detail extracted for {r.ruleset}/{r.rule_id}")
            print(f"  {r.ruleset}/{r.rule_id}: {status}", file=out)
    else:
        print("[4/4] Detail fetch: skipped (no rules)", file=out)

    try:
        md = generate_markdown(rulesets, lang)
        md_lines = len(md.splitlines())
        print(f"\nMarkdown generation: ok ({md_lines} lines)", file=out)
    except Exception as exc:
        errors.append(f"Markdown generation failed: {exc}")
        print(f"\nMarkdown generation: FAILED ({exc})", file=out)

    print(f"\n{'=' * 60}", file=out)
    if errors:
        print(f"  FAILED — {len(errors)} error(s):", file=out)
        for e in errors:
            print(f"    - {e}", file=out)
    else:
        print(f"  PASSED — {total} rules parsed, {n} details verified", file=out)
    print(f"{'=' * 60}\n", file=out)

    return 1 if errors else 0


# ── CLI ─────────────────────────────────────────────────────────────────────


def _resolve_languages(language_arg: str) -> list[LanguageConfig]:
    if language_arg == "all":
        return list(_LANGUAGES.values())
    if language_arg in _LANGUAGES:
        return [_LANGUAGES[language_arg]]
    available = ", ".join(_LANGUAGES.keys())
    print(
        f"Error: unknown --language '{language_arg}'. "
        f"Available: {available}, all",
        file=sys.stderr,
    )
    sys.exit(1)


def _process_language(
    lang: LanguageConfig,
    all_rulesets: dict[str, Ruleset],
    *,
    ruleset_filter: str,
    output_override: Path | None,
    fetch_details: bool,
    test_sample: int | None,
) -> int:
    """Filter, optionally fetch details, and write the markdown file for one language.

    Returns 0 on success / 1 on failure (test mode only); always 0 in normal mode.
    """
    selected = _filter_rulesets(all_rulesets, lang, ruleset_filter)
    if not selected:
        available = sorted(_rulesets_for_language(all_rulesets, lang).keys())
        print(
            f"Error: ruleset '{ruleset_filter}' not found for "
            f"{lang.display_name}.",
            file=sys.stderr,
        )
        if available:
            print(f"Available: {', '.join(available)}", file=sys.stderr)
        else:
            print(
                f"No rulesets matching prefix '{lang.ruleset_prefix}' in listing.",
                file=sys.stderr,
            )
        return 1

    if test_sample is not None:
        return _run_test(selected, lang, sample_size=test_sample)

    if fetch_details:
        rules = [r for rs in selected.values() for r in rs.rules]
        _fetch_details(rules)

    md = generate_markdown(selected, lang)
    output = output_override if output_override is not None else Path(lang.default_output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(md, encoding="utf-8")

    total = sum(len(rs.rules) for rs in selected.values())
    print(f"Wrote {total} {lang.display_name} rules to {output}", file=sys.stderr)
    return 0


def main() -> None:
    p = argparse.ArgumentParser(
        description=(
            "Extract Datadog SAST rules into Claude-readable markdown files,"
            " one per language."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  %(prog)s                              # fetch + write Python file\n"
            "  %(prog)s --language bash              # fetch + write Bash file\n"
            "  %(prog)s --language all               # write all three files\n"
            "  %(prog)s --language go -o rules.md    # custom output path\n"
            "  %(prog)s --no-details                 # skip detail pages (faster)\n"
        ),
    )
    p.add_argument(
        "--language",
        default="python",
        help=(
            "Language to extract: 'python' (default), 'bash', 'go', or 'all'."
            " With 'all', writes one file per language to its default path"
            " (-o is not allowed)."
        ),
    )
    p.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help=(
            "Output markdown file. Only valid with a single --language."
            " Defaults to the language's configured path."
        ),
    )
    p.add_argument(
        "--html",
        type=Path,
        default=None,
        help="Read listing from a local HTML file instead of fetching",
    )
    p.add_argument(
        "--ruleset",
        default="default",
        help=(
            "Ruleset filter (scoped to --language): 'default' (curated subset"
            " if available, else all for the language), 'all' (all rulesets for"
            " the language), or a specific ruleset ID."
        ),
    )
    p.add_argument(
        "--no-details",
        action="store_true",
        help="Skip fetching individual rule detail pages"
        " (faster, but no code examples)",
    )
    p.add_argument(
        "--test",
        nargs="?",
        const=5,
        type=int,
        metavar="N",
        help="Smoke-test mode: fetch listing + N random detail pages (default: 5), "
        "validate extraction, print report, do not write output file",
    )
    args = p.parse_args()

    languages = _resolve_languages(args.language)

    if args.output is not None and len(languages) > 1:
        print(
            "Error: -o/--output cannot be combined with --language all"
            " (each language writes to its own default path).",
            file=sys.stderr,
        )
        sys.exit(1)

    _ensure_playwright()

    # 1) Load listing once, regardless of how many languages we emit
    if args.html is not None:
        if not args.html.exists():
            print(f"Error: file not found: {args.html}", file=sys.stderr)
            sys.exit(1)
        listing_html = args.html.read_text(encoding="utf-8", errors="replace")
    else:
        listing_html = _fetch_listing()

    all_rulesets = _parse_listing_html(listing_html)
    if not all_rulesets:
        print("Error: no rulesets found in the HTML.", file=sys.stderr)
        sys.exit(1)

    fetch_details = not args.no_details and args.test is None

    exit_code = 0
    for lang in languages:
        rc = _process_language(
            lang,
            all_rulesets,
            ruleset_filter=args.ruleset,
            output_override=args.output,
            fetch_details=fetch_details,
            test_sample=args.test,
        )
        exit_code = exit_code or rc

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
