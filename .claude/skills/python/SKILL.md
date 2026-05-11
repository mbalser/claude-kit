---
name: python
description: Use when working in a Python project. Covers uv + ruff + mypy + pytest tooling, mandatory type annotations with lowercase generics, dataclasses, Protocol structural typing, pathlib, f-strings, pytest markers (unit/integration/slow), Python idioms (kwargs at call sites, __all__, default_factory), and Python-specific gotchas (** with float exponent under strict mypy). References python-sast.md for Datadog SAST rules. Pair with /code-quality, /oop-design, /test-discipline.
user-invocable: false
paths: "*.py .python-version"
---

# Python

This skill is the Python-specific bundle. It assumes you have already loaded:

- `/code-quality` — universal block-level rules (DRY, ≤30-line units, max nesting 2, single responsibility, secrets via env vars).
- `/oop-design` — class-level rules (composition over inheritance, CQRS, dispatch dicts, structural typing).
- `/test-discipline` — testing philosophy (happy + error pair, boundary values, 100% coverage, three-tier markers).
- `/commit-changes` — commit message format.

Everything below is Python-specific.

---

## Environment & package management

- Use `uv` for package management (preferred over pip/poetry).
- Python version: defined in `.python-version` or `pyproject.toml`.
- Virtual environment: managed by `uv venv`; never commit `.venv/`.
- Install dependencies: `uv sync` (not `pip install`).
- Add packages: `uv add <package>` (not `pip install`).
- Run scripts: `uv run python ...` or `uv run pytest`.

## Tooling

- Formatter: `ruff format` (not black).
- Linter: `ruff check` (not flake8/pylint).
- Type checker: `mypy` or `pyright`.
- Line length: 88 characters.

**All code must pass `uv run ruff check .` and `uv run ruff format --check .` with zero errors before committing** — fix lint and format issues immediately, never commit code that fails either check.

## Type annotations

- **Mandatory** on all functions, methods, and class attributes — parameters, return types, and instance variables — no exceptions; `-> None` must be written explicitly.
- **Use lowercase generics** — `dict`, `list`, `tuple`, `set`, `type` (not `Dict`, `List`, `Tuple`, `Set`, `Type` from `typing`).
- Use `Protocol` for structural typing of external services (see `/oop-design`).

## Idioms

- **Use `@dataclass`** for any class that primarily holds data (models, events, config, results).
- Prefer `pathlib.Path` over `os.path`.
- Prefer f-strings over `.format()` or `%`.
- Use `dataclasses.field(default_factory=...)` for mutable defaults; never use mutable default arguments.
- Use `__all__` in `__init__.py` to define the public API.
- Raise specific exceptions; never use bare `except:`.
- Use `logging`, not `print`, for application output.

### Always use keyword arguments at call sites

When calling any function, method, or class constructor, pass every argument by name rather than positionally. This applies to both application code and tests.

```python
# correct
Config(host="localhost", port=8080, timeout_s=5.0, retries=3)
Tier.from_score(score=0.5)

# wrong
Config("localhost", 8080, 5.0, 3)
Tier.from_score(0.5)
```

## `**` with float exponent returns `Any` under strict mypy

When the right operand of `**` is a `float` (not `int`), mypy has no typed overload and falls back to `Any`. Under strict mypy, the `Any` propagates and breaks downstream type checks. Three ways to resolve, in order of preference:

1. **`float(...)` constructor** (default choice) — e.g. `float(eta_base * (salience ** alpha))`. Coerces at runtime, producing a statically-typed `float`. Tiny runtime cost; also guards against unexpected operand types.
2. **`typing.cast(float, ...)`** — pure static annotation; zero runtime cost but performs no runtime check. Only use when you are certain all operands are already `float`, since incorrect types would propagate silently.
3. **`math.pow(base, exp)`** — has typed overloads that return `float` directly, avoiding the issue at the source. Uses a function call instead of the `**` operator, so marginally slower.

---

## Testing — pytest

- Framework: `pytest`.
- Run tests: `uv run pytest`.
- Test files mirror `src/` layout: `tests/<subpackage>/test_<module>.py`.
- Use `pytest.fixture` for shared setup; avoid `setUp`/`tearDown`.

### Pytest markers

Tests are split into three tiers via pytest markers (see `/test-discipline` for the 3-tier philosophy). **The default `uv run pytest` must be configured to exclude `slow` and `integration` tests** — add the following to `pyproject.toml`:

```toml
[tool.pytest.ini_options]
addopts = "-m 'not slow and not integration'"
markers = [
    "integration: multi-component flows, data pipelines, report generation",
    "slow: performance benchmarks and large-volume tests",
]
```

With that in place:

| Marker | What it covers | Typical time |
|---|---|---|
| *(none)* | Unit tests — all production logic | seconds |
| `integration` | Multi-component flows, data pipelines, report generation | tens of seconds |
| `slow` | Performance benchmarks, large-volume tests | a minute or more |

When adding new tests:
- Mark cross-component / data-pipeline tests with `@pytest.mark.integration`.
- Mark performance benchmarks with `@pytest.mark.slow`.
- Pure unit tests get no marker.

### Coverage exemptions (pytest-cov)

`/test-discipline` requires 100% line coverage. The pragma syntax in pytest-cov:

- `# pragma: no cover` on a single line, branch, or function — for CLI entry points (`main()`, `_parse_args()`) and formatting/print helpers.
- Whole-file exclusions go under `[tool.coverage.run] omit` in `pyproject.toml`.

Run `uv run pytest --cov=<your_package> --cov-report=term-missing` after implementing a component.

## Common commands

```bash
uv sync                                                                  # install all dependencies
uv run pytest                                                            # run unit tests (default tier)
uv run pytest -m ''                                                      # run ALL tests (incl. integration + slow)
uv run pytest -m '' --cov=<your_package> --cov-report=term-missing       # full coverage report
uv run ruff check .                                                      # lint
uv run ruff format .                                                     # format
uv run ruff format --check .                                             # format check (no writes)
uv run mypy src/                                                         # type check
```

## Definition of Done — concrete commands

For Python projects, the language-agnostic Definition of Done from `/plan-feature` is:

- `uv run pytest -m ''` passes (all tiers).
- `uv run mypy src/` passes (zero errors).
- `uv run ruff check .` passes (zero errors).
- `uv run ruff format --check .` passes (zero reformats).
- 100% line coverage on production code: `uv run pytest -m '' --cov=<your_package> --cov-report=term-missing`.
- No `NotImplementedError` remaining in the implemented component.

---

## SAST rules (Datadog Python)

Follow the Python SAST rules in `python-sast.md` when writing code. These are Datadog static analysis rules covering best practices, code style, and security.

**Precedence:** where a SAST rule is more permissive than a rule in this skill (or in `/code-quality`, `/oop-design`, `/test-discipline`), the project skills win. SAST rules are a floor, not a ceiling. Example: SAST `max-function-lines` allows 200; `/code-quality` requires ≤ 30.

The SAST file is auto-generated by `tools/extract_sast_rules.py`. Never edit it by hand.
