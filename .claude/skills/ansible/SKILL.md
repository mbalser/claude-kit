---
name: ansible
description: Use when working in an Ansible project. YAML formatting, FQCN for every module call, name on every task, idempotency, secrets via vault, blocks for grouping, become at task level, anti-patterns. Pair with `code-quality` (universal block-level rules).
when_to_use: When working with Ansible playbooks, roles, inventories, vars files, or `ansible-galaxy` / `ansible-playbook` commands.
user-invocable: false
---

# Ansible Best Practices Reference

Condensed, deduplicated rules synthesised from the Red Hat Communities of
Practice "Automation Good Practices" guide, the ATIX Ansible Best Practices
blog post, and the Red Hat "10 Great Ansible Practices" article.

## Priority Legend

Each rule is tagged with one of three tiers (RFC 2119-aligned). Tier is set
by the strongest of: (a) the modal verb in the strongest source, (b) ≥ 2
sources independently calling the rule out, (c) blast radius — anything
touching security, secrets, data loss, idempotency, or production safety is
auto-promoted to **[MUST]** regardless of mention count.

- **[MUST]** — Absolute requirement. Violating risks security, data loss,
  irreversibility, broken automation, or breaks consensus across the source
  corpus. Block the merge.
- **[SHOULD]** — Strong recommendation. Quality, maintainability, or team
  consistency. Deviate only with documented reason; reviewer may waive.
- **[MAY]** — Optional / context-dependent. Stylistic polish, advanced
  feature, or single-source recommendation.

Anti-patterns (§16) use **[MUST NOT]** / **[SHOULD NOT]** / **[AVOID]**.

---

## 1. Code Style

### 1.1 YAML formatting
- **[MUST]** Two-space indentation. Tabs are forbidden — YAML rejects them
  and Ansible will not parse the file.
- **[MUST]** Use `.yml`, not `.yaml`, as the file extension (matches
  `ansible-galaxy init` output and the rest of the ecosystem).
- **[MUST]** UTF-8 encoding, LF line endings, trailing newline at EOF.
- **[MUST]** Use boolean `true` / `false`. Do not use `yes`/`no` (Ansible
  legacy) or `True`/`False` (Python). YAML 1.2 only accepts `true`/`false`,
  so the others are a forward-compatibility hazard.
- **[SHOULD]** Keep lines under 120 characters; ansible-lint defaults to
  82 — pick one project-wide and enforce it.
- **[SHOULD]** Use the YAML folding indicator `>-` (not `>`) to wrap long
  scalars. `>` appends a trailing newline, which silently corrupts values
  like filenames or commands.
- **[SHOULD]** Eliminate inline (flow-style) lists and dictionaries; use
  block style.
- **[SHOULD]** Indent list contents one extra level beyond the list key.
- **[SHOULD]** Single space inside Jinja markers: `{{ var_name }}` and
  `{{ var_name | default('x') }}`.
- **[SHOULD]** Double quotes for YAML strings; single quotes for Jinja
  string literals inside `{{ }}`.
- **[SHOULD]** Do not quote module-keyword-like values (`present`, `absent`,
  `latest`); do quote user-facing strings (descriptions, names, messages).
- **[SHOULD]** When a `when:` expression of `and`-clauses gets long, break
  it into a YAML list — Ansible joins list elements with logical AND.

### 1.2 Task / play syntax
- **[MUST]** Spell task arguments out in YAML dictionary style. Do not use
  `key=value` style in playbooks or roles.
- **[MUST]** Use Fully Qualified Collection Names (FQCN) for every module
  call: `ansible.builtin.copy`, `community.general.timezone`. Short names
  resolve through collection paths and break on collection upgrades.
- **[MUST]** `name:` on every task, play, and block. The name surfaces in
  logs, `--list-tasks`, and `--start-at-task`.
- **[SHOULD]** Task names are imperative and describe intent, not
  mechanics: `Ensure nginx is running`, not `Run systemd module`. Start
  with a capital letter.
- **[SHOULD]** In sub-task files, prefix the task name with a short tag
  for the file: `Ensure | install package`. Renders as
  `TASK [myrole : Ensure | install package]` and makes traces readable.
- **[SHOULD]** Apply `become:` at the task level, not the play level — the
  smaller the privilege scope, the smaller the blast radius.
- **[SHOULD]** Use Ansible **blocks** to group related tasks and to
  centralise `when:`, `become:`, `tags:`, and `rescue:`/`always:` for
  rollback handling.
- **[SHOULD]** Avoid comments in playbooks — task names should be
  self-explanatory. Put commentary on variables in `defaults/` or `vars/`.
- **[SHOULD]** Write the `| bool` filter when feeding bare variables into
  conditionals.

### 1.3 Jinja2 idioms
- **[SHOULD]** Split long Jinja templates into multiple files at logical
  section boundaries.
- **[SHOULD NOT]** Use Jinja templates to construct structured data
  (dicts/lists). Prefer filter plugins or `to_yaml`/`to_json` over
  string-templated YAML.
- **[SHOULD]** Custom filter / lookup plugins for non-trivial data
  manipulation; tasks become cleaner than inline Jinja chains.
- **[SHOULD]** Beware bare variables in `when:` — be explicit with
  `is defined`, `| length > 0`, or `| bool`.

---

## 2. Naming Conventions

### 2.1 Universal rules
- **[MUST]** `snake_case` for variables, arguments, dict keys, file names,
  role names, and repository names. Lowercase letters, digits, and `_`
  only.
- **[MUST]** No dashes (`-`) in role names — they break collection imports.
- **[MUST]** No special characters in variable names beyond underscore.
  Names must be valid Python identifiers; Ansible may stop accepting
  non-identifier names in a future release, and Jinja2 already chokes on
  dots in keys.
- **[MUST]** Prefix every variable, default, argument, fact, and tag in a
  role with the role name (`apache_port`, `nginx_max_keepalive`, never
  bare `port`). Three independent sources call this out — name collisions
  between roles are a top cause of silent breakage.
- **[SHOULD]** Internal (private) role variables get a double-underscore
  prefix: `__myrole_internal_state`.
- **[SHOULD]** Modules shipped inside a role: also prefixed `$ROLENAME_`.
- **[SHOULD]** Pattern `object[_feature]_action` (e.g. `user_admin_create`,
  `db_backup_run`) — sorts naturally on disk.
- **[SHOULD]** Use mnemonic, descriptive, fully-spelled names. Don't
  abbreviate beyond necessity; capitalise unavoidable abbreviations.
- **[SHOULD NOT]** Number roles or playbooks (`01-foo`, `02-bar`) — order
  of execution changes; the numbers lie.

### 2.2 Boolean and unit-bearing variables
- **[SHOULD]** Boolean variables use a positive form
  (`enable_ssl`, not `disable_ssl`).
- **[SHOULD]** Numeric variables include the unit
  (`timeout_seconds`, `ram_size_gb`, `disk_size_gib`).

---

## 3. File Layout & Conventions

### 3.1 Standard role directory
A role created with `ansible-galaxy role init` follows this skeleton.
Trim what you don't use; do not invent ad-hoc layouts.
```
roles/<role_name>/
├── defaults/main.yml          # user-overridable defaults
├── vars/main.yml              # role constants & platform vars
├── tasks/main.yml             # entry tasks
├── handlers/main.yml          # notified handlers
├── templates/                 # *.j2 templates
├── files/                     # static files for copy/etc.
├── meta/main.yml              # galaxy metadata
├── meta/argument_specs.yml    # argument validation
├── README.md                  # see §13
└── molecule/                  # test scenarios (§11)
```

- **[MUST]** Remove unused directories scaffolded by `ansible-galaxy init`.
- **[SHOULD]** `defaults/main.yml` holds every input the user can override.
  `vars/main.yml` holds role-internal constants and platform-specific
  data. **Do not** put user-facing tunables in `vars/` — `vars` has high
  precedence and is hard to override cleanly.
- **[SHOULD]** Document every public default in `defaults/main.yml`
  inline, including commented-out variables that have no sensible default
  (so users can discover them).
- **[SHOULD NOT]** Define a default if there is no safe default — better
  to fail fast than do the wrong thing silently.

### 3.2 Project layout
- **[SHOULD]** Use roles for *anything reusable*. Playbooks should be a
  list of `roles:` plus orchestration glue, not a dumping ground for
  tasks.
- **[SHOULD]** One playbook per purpose; compose by reshuffling roles, not
  by branching logic inside a single mega-playbook.
- **[MUST]** Pick **either** the `roles:` section **or** the `tasks:`
  section in a play, never both — execution order between the two is
  surprising.
  - Use `roles:` for static, ordered role inclusion.
  - Use `tasks:` with `import_role` / `include_role` when you need
    dynamism, conditionals, or tags applied to a role.

### 3.3 Inventory layout
- **[MUST]** Treat inventory as a structured directory, not a single file:
```
inventory/<env>/
├── hosts.yml                  # static hosts/groups
├── group_vars/<group>/*.yml   # group variables (sharded)
├── host_vars/<host>/*.yml     # host variables (sharded)
└── *.yml                      # dynamic inventory plugin configs
```
- **[MUST]** **Separate inventories per environment** (`dev`, `staging`,
  `prod`). Sharing a single inventory is how experimental changes reach
  production.
- **[SHOULD]** Encrypt sensitive `*_vars` files with `ansible-vault`; keep
  the rest unencrypted for diffing.
- **[SHOULD]** Each managed host belongs to **exactly one** "type" group.
  Other groups describe attributes, not identity.
- **[SHOULD]** Don't reference host group names inside role logic. If you
  must, expose them as parameters so callers can rebind.

### 3.4 Collections
- **[SHOULD]** Distribute related roles as an Ansible **collection**;
  collections give a namespace, ship plugins, and are a prerequisite for
  Execution Environments.
- **[MUST]** Collections published to Galaxy / Automation Hub use strict
  semantic versioning `X.Y.Z[ab][W]`.
- **[SHOULD]** A collection ships its own `README.md`, `LICENSE` (or
  `COPYING`), supported `ansible-core` versions, and required Python
  libraries.
- **[SHOULD]** Generate plugin docs from the source (don't hand-write).

---

## 4. Architecture Invariants

The hierarchy below is mandatory; every change must fit one of these
layers.

1. **Module / plugin** — single Ansible task primitive (built-in,
   collection-shipped, or custom).
2. **Role** — one capability, parameterised, idempotent, distribution-
   agnostic. The unit of reuse.
3. **Playbook** — orchestrates roles against an inventory pattern. No
   business logic.
4. **Project / collection** — bundles roles, plugins, inventory layout,
   and CI for delivery.

Hard rules:
- **[MUST]** Every task is **idempotent**. Re-running a role with the
  same parameters produces no changes after the first successful run.
- **[MUST]** Inventory is the single source of desired state. Discovered
  ("As-Is") facts and configured ("To-Be") variables are conceptually
  separate; do not mix them.
- **[MUST]** No business logic in playbooks. Logic lives in roles or
  custom modules.
- **[MUST]** Roles must work in `--check` mode. If a role genuinely cannot
  (e.g., depends on output from a not-yet-created resource), document it
  in the README and fail loudly with a useful message.
- **[SHOULD]** Roles are *outcome-oriented*, not implementation-oriented.
  `nginx_reverse_proxy`, not `apt_install_nginx_then_edit_conf_d`.
- **[SHOULD]** Loosely coupled, hierarchical content
  (landscape → type → function → component).
- **[SHOULD]** Roles should be applicable repeatedly without side effects
  beyond the documented outcome.

---

## 5. Variables

### 5.1 Where variables live
Order of preference, simplest first:
1. Role `defaults/main.yml` — public, overridable.
2. Inventory `group_vars` / `host_vars` — desired state per environment.
3. Role `vars/main.yml` — internal constants only.
4. `set_fact` / `register` — computed at runtime.

- **[MUST]** Do not encode desired state with `--extra-vars`. Extra vars
  vanish with the shell history; the inventory must be reproducible.
  Use extra vars only for ad-hoc troubleshooting, debug toggles, or
  guard rails (`are_you_really_sure: true`).
- **[MUST]** Mark facts/registers and inventory variables with distinct
  names — do not shadow gathered facts.
- **[SHOULD]** Avoid `vars:` and `vars_files:` at the play level — they
  blur the line between code and data and add yet another precedence
  level. Prefer inventory.
- **[SHOULD]** Avoid `include_vars` for desired state. Use it only when
  loading platform-specific data files indexed by `ansible_facts`.
- **[SHOULD]** Reference facts via bracket notation:
  `ansible_facts['distribution']`, not `ansible_distribution`. Bracket
  form survives fact-injection conflicts.
- **[SHOULD]** `meta/argument_specs.yml` declares the role interface.
  Validation runs at role-start, so bad input fails fast instead of
  exploding mid-apply.

### 5.2 Platform-specific variables
- **[SHOULD]** Load distribution/version-specific vars at the **top** of
  `tasks/main.yml` via `include_vars` with `lookup('first_found')`,
  loading least-specific to most-specific (`os_family.yml` →
  `distribution.yml` → `distribution_version.yml`).
- **[SHOULD]** Use absolute paths anchored at `{{ role_path }}/` when
  including files; relative paths can match files in a *different* role
  on the search path.
- **[SHOULD]** Symlink near-identical platform var files to keep them DRY.
- **[MAY]** A `default.yml` with `skip: true` removes the noise when no
  match exists.

### 5.3 Provider abstraction (multi-implementation roles)
- **[SHOULD]** Expose `${role}_provider` to pick an implementation; default
  to detecting what's already running on the host so the role doesn't
  silently swap a service out from under the user.

---

## 6. Roles

### 6.1 Role design
- **[MUST]** A role is idempotent and supports check mode (or documents
  why not).
- **[SHOULD]** A role does **one** thing well; place shared functionality
  in a sub-role rather than copying tasks.
- **[SHOULD]** Roles document: purpose, supported platforms, inputs
  (with defaults), outputs/side-effects, idempotency status (true/false),
  atomicity, and rollback behaviour.
- **[SHOULD]** A role declares its argument schema in
  `meta/argument_specs.yml`; mandatory inputs without defaults are
  flagged by validation.
- **[SHOULD]** When a role generates files, set `backup: true` on the
  module call.
- **[SHOULD]** Templates begin with `{{ ansible_managed | comment }}` so
  operators know not to hand-edit. Do **not** include "last modified"
  timestamps in template headers — they break idempotency.

### 6.2 Tags
- **[MUST NOT]** Ship tags whose isolated execution leaves the system in a
  broken state (e.g., a `restart` tag with no `configure`).
- **[SHOULD]** Tags address one of two purposes only: (a) the role name
  itself, or (b) a coherent operational outcome (`backup`, `monitoring`).
- **[SHOULD]** Prefix role-defined tags with the role name.
- **[SHOULD]** Document every tag in the role README.
- **[SHOULD]** Apply tags via `import_role` (static) or
  `include_role: apply: tags:` (dynamic).

### 6.3 Versioning & distribution
- **[MUST]** Tag releases with semantic versioning (`vMAJOR.MINOR.PATCH`).
- **[SHOULD]** `0.y.z` until the role's interface is declared stable.
- **[MUST]** Galaxy / Automation Hub uploads use strict
  `X.Y.Z[ab][W]` form.

---

## 7. Playbooks

- **[MUST]** Keep playbooks short. They list roles and orchestrate them;
  task lists belong in roles.
- **[MUST]** Pick `roles:` **or** `tasks:` (see §3.2).
- **[SHOULD]** Use `import_*` whenever possible — imports surface tasks
  in `--list-tasks`/`--list-tags` and fail at parse time.
- **[SHOULD]** Use `include_*` only when (a) looping, (b) the file path
  contains a runtime variable, or (c) tags must apply only to the
  included subset.
- **[SHOULD]** Rely on inventory for host loops; do **not** maintain a
  parallel list of hosts in a variable.

---

## 8. Modules & Plugins

### 8.1 Module selection
- **[MUST]** Prefer a dedicated module over `command`/`shell`/`raw`/
  `script`. The dedicated module knows about state and check mode.
- **[MUST]** When `command` or `shell` is unavoidable: add a code comment
  justifying it, set `creates:` / `removes:` so it is idempotent, and add
  `changed_when:` / `failed_when:` for accurate change reporting.
- **[SHOULD]** Prefer `command` to `shell` unless you genuinely need a
  shell (pipes, redirection, expansion).

### 8.2 Custom plugin development
- **[SHOULD]** Bootstrap with the official Ansible plugin builder; keep
  entry files small; move reusable code to `module_utils/`.
- **[SHOULD]** Follow PEP 8. Add docstrings to all public modules,
  classes, methods, and the constructor.
- **[SHOULD]** Use Python type hints (Sphinx reST docstrings document
  parameters / yields / raises / returns).
- **[SHOULD]** Use `pytest`, not `unittest`, for plugin tests.
- **[SHOULD]** Use `AnsibleModule` helpers for warnings, deprecations,
  and failure exits; use the `Display` class for verbosity-gated
  messages.
- **[SHOULD]** Pick one argspec style per collection and stick to it.

---

## 9. Secrets & Sensitive Data

- **[MUST]** Never commit secrets in plaintext — not in playbooks, not in
  `vars/`, not in inventory, not in templates, not in commits.
- **[MUST]** Encrypt sensitive variables and files with `ansible-vault`.
  Single-variable encryption (`ansible-vault encrypt_string`) is fine
  for tokens; full-file encryption with an `_unencrypted_` indirection
  layer keeps diffs reviewable.
- **[MUST]** The vault password lives in a secret manager (Hashicorp
  Vault, AWS Secrets Manager, Jenkins credential, GitHub Actions secret,
  CyberArk, Conjur). It is **never** committed, never `echo`-ed into a
  file in CI.
- **[MUST]** Mark sensitive task results `no_log: true` so they don't
  leak into logs.
- **[SHOULD]** Prefer dynamic, short-lived credentials (OIDC, instance
  metadata, role assumption) over long-lived static secrets.

---

## 10. Idempotency & Change Reporting

- **[MUST]** Every task is idempotent. Verified by running the role twice
  in CI: the second run reports zero changes.
- **[MUST]** When a task wraps `command`/`shell`, set `changed_when:` to
  reflect actual state change. The default — "always changed" — breaks
  every downstream `notify`/`when:`-on-changed pattern.
- **[MUST]** Set `failed_when:` whenever the module's default exit-code
  policy doesn't match what success means in your context.
- **[SHOULD]** Use `creates:` / `removes:` on `command`/`shell` for
  free idempotency on file-producing commands.
- **[SHOULD]** When the underlying CLI offers `--dry-run`/`--check`,
  wire it up so the task is honest in check mode.
- **[SHOULD]** A role that genuinely cannot be idempotent fails loudly
  in check mode and says why in the README.

---

## 11. Testing Standards

Required gates per role/collection, in CI, blocking merge:

| Gate | Command | Pass criterion | Priority |
|------|---------|----------------|----------|
| YAML lint | `yamllint .` | exit 0 | **[MUST]** |
| Ansible lint | `ansible-lint` | exit 0, no skipped rules without justification | **[MUST]** |
| Syntax check | `ansible-playbook --syntax-check` on every playbook | exit 0 | **[MUST]** |
| Argument spec | role reaches first task without arg-spec failure | exit 0 | **[MUST]** |
| Idempotency | apply role twice; second run reports `changed=0` | passes | **[MUST]** |
| Check mode | `ansible-playbook --check` against test inventory | passes | **[SHOULD]** |
| Molecule | `molecule test` per scenario (create → converge → idempotence → verify → destroy) | all pass | **[SHOULD]** |
| Plugin unit | `pytest` over `plugins/` | all pass; coverage per `test-discipline` (100% line coverage) | **[SHOULD]** |
| Secret scan | `gitleaks` or equivalent | no findings | **[MUST]** |

Rules:
- **[MUST]** Every role ships at least one Molecule scenario covering its
  primary outcome on every supported distribution.
- **[MUST]** Idempotency is checked, not assumed — a re-run reporting
  `changed=0` is the gate.
- **[SHOULD]** Coverage target: every code path that creates or modifies
  state on a host is exercised by at least one Molecule scenario or
  playbook test. Track unexercised inputs as gaps.
- **[SHOULD]** Use the imperative test commands during local debugging:
  `--check`, `--diff`, `--step`, `--start-at-task`, `-vvvv` — don't
  ship them in CI.
- **[MAY]** `serial:` based rolling tests for roles that affect clusters.

---

## 12. CI/CD & Git Workflow

- **[MUST]** Playbooks, roles, inventory, and variables live in version
  control (Git). Commit early, commit often.
- **[SHOULD]** GitHub flow: short-lived branches, PR review required,
  `main` is the source of truth.
- **[SHOULD]** Pre-commit hooks run `yamllint`, `ansible-lint`, secret
  scanning, and `ansible-playbook --syntax-check`.
- **[MUST]** PR pipeline runs every gate from §11.
- **[MUST]** Promotion `dev → staging → prod` runs the same role/version
  artefact; no per-env source forks.
- **[SHOULD]** One logical change per commit. Imperative subject ≤ 72
  chars; body explains *why*; reference the ticket.
- **[SHOULD]** Releases are signed tags following SemVer.
- **[SHOULD]** CI signs and verifies content (`ansible-galaxy collection
  publish` with GPG / Sigstore, where available).
- **[MUST]** Never bypass required checks (`--no-verify`, force-merge to
  protected branches) without an incident-grade justification.

---

## 13. Documentation

- **[MUST]** Every role: `README.md` covering purpose, supported
  platforms, requirements, role variables (with defaults), example
  playbook, dependencies, idempotency status, and known limitations.
- **[MUST]** Every collection: `README.md`, `LICENSE`/`COPYING`, declared
  `ansible-core` compatibility, declared external dependencies (Python
  libraries, system packages).
- **[SHOULD]** Use fully qualified role names in README examples
  (`mynamespace.mycollection.myrole`).
- **[SHOULD]** Use RFC 5737 (IPv4), RFC 3849 (IPv6), and RFC 7042 (MAC)
  example addresses; never bake real customer values into examples.
- **[SHOULD]** Plugin docs are generated from source (DOCUMENTATION /
  EXAMPLES / RETURN blocks); avoid drift by never hand-writing them.
- **[SHOULD]** Document every tag in the role README.
- **[SHOULD]** When a role requires `gather_facts: true`, list the facts
  it needs and fail with a clear message if they're missing.
- **[MAY]** Architecture diagrams, runbooks, and rollback procedures
  live in `docs/`.

---

## 14. Performance

- **[SHOULD]** Cache facts when gathering is expensive; refresh via a
  dedicated periodic job rather than every run.
- **[SHOULD]** Gather only the facts the role needs (`gather_subset:`).
- **[SHOULD]** Use `serial:` to bound concurrency for cluster-wide
  changes; pair with health checks to fail rolling.
- **[SHOULD]** Gate verbose `debug:` output on `verbosity: 2` (or higher)
  so production runs stay readable.

---

## 15. Definition of Done (per role / per change)

A change is **not** done until every **[MUST]** item is ticked.
**[SHOULD]** items must also be ticked or explicitly waived by the
reviewer with a documented reason.

- [ ] **[MUST]** `yamllint` clean.
- [ ] **[MUST]** `ansible-lint` clean (no `# noqa` without justification).
- [ ] **[MUST]** `ansible-playbook --syntax-check` passes for every
      affected playbook.
- [ ] **[MUST]** Two consecutive runs of the role report `changed=0` on
      the second run (idempotency gate).
- [ ] **[SHOULD]** `--check` mode passes against the test inventory.
- [ ] **[SHOULD]** Molecule scenarios pass for every supported platform.
- [ ] **[SHOULD]** Plugin `pytest` suite passes; coverage meets the
      `test-discipline` target (100% line coverage on production code).
- [ ] **[MUST]** No secrets in plaintext; vaulted variables use the
      project vault scheme; `no_log: true` on sensitive task output.
- [ ] **[MUST]** Every task, play, and block has a `name:`.
- [ ] **[MUST]** All module calls use FQCN.
- [ ] **[MUST]** All role variables, tags, and shipped modules carry
      the role-name prefix.
- [ ] **[MUST]** `meta/argument_specs.yml` reflects the current role
      interface.
- [ ] **[MUST]** No `command`/`shell` without an `# why` comment plus
      `creates:`/`removes:` or `changed_when:`.
- [ ] **[SHOULD]** `defaults/main.yml` documents every public variable;
      `vars/main.yml` holds only internal constants.
- [ ] **[SHOULD]** README updated: inputs, outputs, examples, tags,
      idempotency status, supported platforms.
- [ ] **[SHOULD]** Templates begin with `{{ ansible_managed | comment }}`.
- [ ] **[SHOULD]** SemVer tag bumped if behaviour or interface changed.
- [ ] **[SHOULD]** Commit messages follow conventional style; PR links
      the ticket and summarises the change.
- [ ] **[MUST]** Debug statements left in code are gated by `verbosity:`
      ≥ 2, or removed before merge.

---

## 16. Anti-Patterns (reject on review)

- **[MUST NOT]** Tabs in YAML files.
- **[MUST NOT]** Secrets in plaintext (commits, logs, `vars/`, templates).
- **[MUST NOT]** Plays/roles that are not idempotent and do not declare it.
- **[MUST NOT]** Sharing one inventory across `dev` / `staging` / `prod`.
- **[MUST NOT]** Defining desired state via `--extra-vars`.
- **[MUST NOT]** Mixing `roles:` and `tasks:` sections in the same play.
- **[MUST NOT]** Module calls without FQCN in new code.
- **[MUST NOT]** `key=value` task argument style in new playbooks/roles.
- **[MUST NOT]** Role variables, tags, or shipped modules without the
  role-name prefix.
- **[MUST NOT]** Tags that leave the system inconsistent if executed
  alone (e.g., `restart` without `configure`).
- **[MUST NOT]** Hard-coded host group names referenced inside role logic.
- **[MUST NOT]** `--no-verify`, force-pushes to `main`, or skipping
  required CI checks.
- **[SHOULD NOT]** `command`/`shell` when a dedicated module exists.
- **[SHOULD NOT]** `vars/main.yml` used to ship user-facing tunables
  (precedence makes them un-overridable).
- **[SHOULD NOT]** Default values in `defaults/main.yml` for variables
  that have no safe default — fail fast instead.
- **[SHOULD NOT]** "Last modified" timestamps in templates — they break
  idempotency on every run.
- **[SHOULD NOT]** Numbered roles or playbooks (`01-foo`, `02-bar`).
- **[SHOULD NOT]** Maintaining a custom list of hosts parallel to the
  inventory.
- **[SHOULD NOT]** Long Jinja templates building structured data; use a
  filter plugin or `to_yaml`/`to_json`.
- **[SHOULD NOT]** Bare variables in `when:` without `is defined` /
  `| bool` / `| length`.
- **[AVOID]** Comments inside playbook task bodies (the task `name:` is
  the comment). Variable commentary lives in `defaults/`/`vars/`.
- **[AVOID]** YAML `>` folding — use `>-` to suppress the trailing
  newline that silently corrupts values.
- **[AVOID]** `unittest` for plugin tests — use `pytest`.
- **[AVOID]** Shortened/abbreviated identifiers when the long form fits
  on the line.
