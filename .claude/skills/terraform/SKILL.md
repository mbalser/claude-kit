---
name: terraform
description: Use when working in a Terraform project. terraform fmt + validate, snake_case identifiers, module structure, state handling, naming conventions, security, anti-patterns. Pair with `code-quality` (universal block-level rules).
when_to_use: When editing Terraform configuration (`*.tf`, `*.tfvars`) or reviewing infrastructure-as-code changes.
user-invocable: false
paths: ["*.tf", "*.tfvars", "*.tftpl", "terragrunt.hcl"]
---

# Terraform Best Practices Reference

Condensed, deduplicated rules synthesised from HashiCorp, Google Cloud, Anton
Babenko's `terraform-best-practices`, `terraform-best-practices.com`, and Pawel
Piwosz's "10 Terraform Best Practices That Actually Matter".

## Priority Legend

Each rule is tagged with one of three tiers (RFC 2119-aligned):

- **[MUST]** — Absolute requirement. Violating risks security, data loss,
  irreversibility, or breaks consensus across the source corpus. Block the
  merge.
- **[SHOULD]** — Strong recommendation. Quality, maintainability, or team
  consistency. Deviate only with documented reason; reviewer may waive.
- **[MAY]** — Optional / context-dependent. Stylistic polish, advanced
  feature, or single-source recommendation.

Anti-patterns (§15) use **[MUST NOT]** / **[SHOULD NOT]** / **[AVOID]**.

---

## 1. Code Style

### 1.1 Formatting
- **[MUST]** Run `terraform fmt -recursive` before every commit; CI runs
  `terraform fmt -check` and fails on diff.
- **[MUST]** Use 2-space indentation, spaces only (no tabs).
- **[MUST]** Trim trailing whitespace.
- **[MUST]** Run `terraform validate` in every affected directory before
  merge.
- **[SHOULD]** Ship an `.editorconfig` enforcing the above for `*.tf` and
  `*.tfvars`.
- **[SHOULD]** Align `=` signs for consecutive single-line arguments at the
  same nesting level.
- **[SHOULD]** One blank line between top-level blocks; one blank line
  between argument groups inside a block.
- **[SHOULD]** Place all arguments first, then nested blocks; meta-arguments
  (`count`, `for_each`, `provider`, `lifecycle`, `depends_on`) separated from
  regular arguments by a blank line.
- **[SHOULD]** Run `tflint` in pre-commit and CI.

### 1.2 Comments
- **[SHOULD]** Use `#` only. `//` and `/* */` are supported but not
  idiomatic.
- **[SHOULD]** Default to no comments. Only comment the *why* (constraints,
  surprises, workarounds), never the *what*.
- **[MAY]** Section header banners (`# ----` or `######`) are acceptable.

### 1.3 Idioms
- **[SHOULD]** Prefer simple types (`string`, `number`, `bool`, `list`,
  `map`) over `object()` unless strict schema is required. Use `any` only to
  disable validation at deeper levels.
- **[SHOULD]** Prefer boolean conditions over `length(...)`:
  `count = var.create ? 1 : 0`, not `count = length(var.x) > 0 ? 1 : 0`.
- **[SHOULD]** Prefer `try()` over `element(concat(...))`.
- **[SHOULD]** Use `templatefile()` (and `.tftpl` files in `templates/`)
  instead of inline HereDocs for any non-trivial script or config.
- **[SHOULD]** Build complex logic in `locals` rather than chaining
  ternaries on one line.
- **[SHOULD]** Reference resource attributes directly (not via inputs) so
  the dependency graph stays intact.

---

## 2. Naming Conventions

### 2.1 Universal rules
- **[MUST]** `snake_case` everywhere in Terraform identifiers; lowercase
  letters and digits only.
- **[MUST]** Underscores `_`, never dashes `-`, in identifier names. Dashes
  are fine in argument **values** (DNS names, cloud resource `name`
  attributes).
- **[MUST]** Never repeat the resource type inside the local name.
  - Good: `resource "aws_route_table" "public" {}`
  - Bad:  `resource "aws_route_table" "public_route_table" {}`
- **[SHOULD]** Singular nouns for resource/data identifiers. Plurals only
  for variables and outputs whose type is `list(...)` or `map(...)`.
- **[SHOULD]** Use `this` as the local name for single-resource modules or
  when no descriptive name fits. Use `main` for singletons. Use meaningful
  names (`primary`, `secondary`) when more than one of the same type exists.
- **[SHOULD]** Boolean variables get positive names:
  `enable_external_access`, not `disable_external_access`.
- **[SHOULD]** Numeric variables include units: `ram_size_gb`,
  `disk_size_gib`, `timeout_seconds`. Binary prefixes for storage, decimal
  for everything else.

### 2.2 Outputs
- **[SHOULD]** Pattern: `{name}_{type}_{attribute}` (e.g. `web_instance_id`,
  `db_subnet_ids`).
- **[SHOULD]** Drop a leading `this_` when an output aggregates multiple
  resources.
- **[SHOULD]** Plural names when returning a list/map.

### 2.3 Module repositories
- **[SHOULD]** `terraform-<PROVIDER>-<NAME>` (e.g. `terraform-aws-vpc`,
  `terraform-google-vault`). One module per repo for independent
  versioning.

---

## 3. File Layout & Conventions

### 3.1 Required files (every module / root)
| File | Purpose | Priority |
|------|---------|----------|
| `main.tf` | Resources, data sources, module calls. | **[MUST]** |
| `variables.tf` | Input variables, alphabetical. | **[MUST]** |
| `outputs.tf` | Outputs, alphabetical. | **[MUST]** |
| `versions.tf` (or `terraform.tf`) | `terraform` block: `required_version`, `required_providers`. | **[MUST]** |
| `providers.tf` | Provider configuration blocks. | **[MUST]** (root) / **[SHOULD]** (module) |
| `backend.tf` | Backend configuration (root only). | **[MUST]** (root) |
| `locals.tf` | Locals shared across files. | **[SHOULD]** |
| `README.md` | Purpose, inputs, outputs, examples — generated by `terraform-docs`. | **[MUST]** |

- **[SHOULD]** Locals used in only one file may live at the top of that
  file; otherwise put them in `locals.tf`.

### 3.2 Splitting `main.tf`
- **[SHOULD]** Once `main.tf` is non-trivial, split by **logical group**,
  not per resource: `network.tf`, `compute.tf`, `storage.tf`, `iam.tf`,
  `loadbalancer.tf`. A maintainer must be able to guess which file a
  resource lives in without grepping.

### 3.3 Module repository layout
- **[SHOULD]** Follow the standard layout below; **[MUST]** keep the repo
  root limited to Terraform files and repo metadata.
```
.
├── main.tf
├── variables.tf
├── outputs.tf
├── versions.tf
├── README.md
├── modules/<sub-module>/   # nested reusable modules
├── examples/<example>/     # runnable examples, each with its own README
├── files/                  # static assets referenced by file()
├── templates/              # *.tftpl files for templatefile()
├── scripts/                # custom scripts (use sparingly)
├── helpers/                # non-Terraform helper scripts
└── docs/                   # extra docs, diagrams (mermaid, cloudcraft)
```

### 3.4 `.gitignore` (mandatory entries)
- **[MUST]** Exclude:
```
.terraform/
*.tfstate
*.tfstate.*
*.tfstate.lock.info
crash.log
*.tfplan
*.auto.tfvars
*.tfvars            # if they may contain secrets; otherwise allow per-env
```
- **[MUST]** Always commit: `.terraform.lock.hcl`, all `*.tf`, `README.md`,
  `.gitignore`.

---

## 4. Architecture Invariants

The hierarchy below is mandatory; every change must fit one of these
layers.

1. **Resource** — atomic provider object (`aws_vpc`,
   `google_compute_instance`).
2. **Resource module** — group of tightly-coupled resources implementing
   one capability (e.g. VPC + subnets + NAT). Keep these "as plain as
   possible": no business logic, minimal opinions, fully parameterised.
3. **Infrastructure module** — composes resource modules within one
   boundary (region/account). Owns provider configuration.
4. **Composition** — top-level deployment spanning multiple infrastructure
   modules across regions/accounts/clouds. The only place where
   `terraform.tfvars` is allowed.

Hard rules:
- **[SHOULD]** Modules must earn their keep. Do not wrap a single resource
  in a module without added value.
- **[MUST]** Pass data via outputs and data sources, never via shared
  mutable state. Cross-composition reads use `terraform_remote_state` or
  provider data sources.
- **[MUST]** Remote state from day one. Never commit `*.tfstate`, never rely
  on local state. Backend must support locking, versioning, encryption,
  and ACLs.
- **[SHOULD]** One state per (environment × domain). Split monoliths along
  network / security / compute / data lines so blast radius and apply
  time stay small.
- **[SHOULD]** No Terraform workspaces for environments. Use
  directory-per-environment with separate state files; workspaces are
  local-only and easy to misuse.
- **[MUST]** Never `apply` without a reviewed `plan`.
- **[MUST]** Stateful resources (databases, persistent disks, KMS keys)
  carry `lifecycle { prevent_destroy = true }`.

---

## 5. Variables

Order inside each `variable` block:
```
variable "x" {
  description = "..."   # required
  type        = string  # required
  default     = null    # optional
  nullable    = false   # when null is invalid
  sensitive   = true    # for secrets/keys
  validation { ... }    # when constraints exceed the type system
}
```

Rules:
- **[MUST]** `description` and explicit `type` on every variable.
- **[MUST]** Mark passwords, tokens, private keys `sensitive = true`.
- **[SHOULD]** Provide defaults only for environment-independent settings.
  Omit defaults for things like `project_id`, `region`, `environment`.
- **[SHOULD]** Avoid empty defaults unless the API accepts empty values.
- **[SHOULD]** Add `validation` blocks for enums, CIDR shapes, length
  bounds — surface errors before plan instead of at apply.
- **[SHOULD]** Parameterise judiciously: only expose what genuinely varies.
- **[MAY]** For Terraform ≥ 1.3, use object attributes with `optional()`
  defaults rather than scattering `lookup()` calls.

---

## 6. Outputs

Order: `description`, `value`, `sensitive`.

- **[MUST]** `description` on every output.
- **[MUST]** Mark sensitive outputs `sensitive = true`.
- **[SHOULD]** Expose every potentially useful attribute, especially in
  reusable modules.
- **[SHOULD]** Reference resource attributes directly to preserve the
  dependency graph.

---

## 7. Resources & Data Sources

Argument order inside a resource block:
1. `count` or `for_each` (one blank line after).
2. Non-block scalar arguments.
3. Nested blocks.
4. `tags` (last real argument).
5. `lifecycle` block.
6. `depends_on`.

Rules:
- **[SHOULD]** Follow the argument order above.
- **[SHOULD]** Declare data sources **before** the resources that consume
  them. If `data` blocks become numerous, hoist them into `data.tf`.
- **[SHOULD]** `count` for "near-identical" or conditional resources;
  `for_each` when arguments differ per instance and a stable key exists.
- **[SHOULD]** When `count` depends on a user-supplied variable that is
  not yet known, gate with a separate `enable_x` boolean to avoid
  "value of count cannot be computed" errors.
- **[MUST]** Do not hardcode IDs (AMIs, image SHAs, account numbers,
  region strings). Use data sources or variables.
- **[SHOULD]** Add a one-line comment when the effect of `count`/`for_each`
  is non-obvious.

---

## 8. Providers & Versioning

- **[MUST]** Pin Terraform with `required_version = ">= X.Y, < X.(Y+1)"`
  (or stricter) in `versions.tf`.
- **[MUST]** Pin every provider in `required_providers` with both `source`
  and `version`.
- **[MUST]** Pin module sources to an exact tag or `~> MAJOR.MINOR`.
- **[MUST]** Commit `.terraform.lock.hcl`.
- **[SHOULD]** All providers declared in one file. Default provider first
  (no `alias`), aliased providers after with `alias` as the first
  argument.
- **[SHOULD]** Pass providers explicitly into modules via the
  `providers = { ... }` map.

---

## 9. Secrets & Sensitive Data

- **[MUST]** Never hardcode secrets in `.tf`, `.tfvars`, or commits.
- **[MUST]** Fetch secrets at runtime via data sources (Vault, AWS Secrets
  Manager, GCP Secret Manager, SSM Parameter Store).
- **[MUST]** State is plaintext: encrypt at rest, restrict ACLs, audit
  access.
- **[MUST]** CI/CD: inject credentials via the platform's secret store
  (GitHub Actions secrets, GitLab CI variables, OIDC federation). Never
  via `echo` into a file.
- **[SHOULD]** Use Terraform 1.11+ **write-only arguments** where
  available so secrets never persist in state.
- **[SHOULD]** HCP Terraform / Enterprise: prefer dynamic provider
  credentials and Sentinel policies that ban `local-exec` and external
  data sources for secret exfiltration.

---

## 10. State Management

- **[MUST]** Remote backend with **locking** (S3 + DynamoDB, GCS, Azure
  Blob, HCP Terraform). Lock is mandatory; no exceptions.
- **[MUST]** Versioning + server-side encryption + access logging on the
  state bucket.
- **[SHOULD]** One state file per (environment × domain). Do not share
  state across domains; use `terraform_remote_state` or provider data
  sources for reads.
- **[SHOULD]** Never share full state files between teams.

---

## 11. Testing Standards

Required gates per module, in CI, blocking merge:

| Gate | Command | Pass criterion | Priority |
|------|---------|----------------|----------|
| Format | `terraform fmt -check -recursive` | exit 0 | **[MUST]** |
| Init | `terraform init -backend=false` | exit 0 | **[MUST]** |
| Validate | `terraform validate` | exit 0 | **[MUST]** |
| Lint | `tflint --recursive` | exit 0 | **[SHOULD]** |
| Security scan | `tfsec` or `checkov` or `trivy config` | no high/critical | **[MUST]** |
| Unit tests | `terraform test` (HCL test files in `tests/`) | all pass | **[SHOULD]** |
| Integration | apply `examples/<example>/` against a sandbox account | apply + destroy clean | **[SHOULD]** |
| Plan | `terraform plan -out=tfplan` (per env) | no unexpected drift | **[MUST]** |

Rules:
- **[SHOULD]** Every module ships at least one runnable example under
  `examples/` and one `terraform test` file under `tests/`.
- **[SHOULD]** Variable validation, `precondition`/`postcondition`, and
  `check` blocks are guardrails, **not** substitutes for tests.
- **[MUST]** The `plan` output is the artifact promoted between CI stages;
  `apply` only runs against an approved plan.
- **[SHOULD]** Coverage target: every module path that creates resources
  must be exercised by at least one example or test. Track unexercised
  inputs as gaps.

---

## 12. CI/CD & Git Workflow

- **[SHOULD]** **GitHub flow**: short-lived feature branches, PR review
  required, `main` is the source of truth.
- **[SHOULD]** Pre-commit hooks: `terraform fmt`, `terraform validate`,
  `tflint`, `terraform-docs`, `tfsec`/`checkov`.
- **[MUST]** PR pipeline runs all gates from §11 and posts the plan as a
  comment.
- **[MUST]** Apply gated by manual approval; promotion goes
  dev → staging → prod with the same plan artifact where feasible.
- **[SHOULD]** Commit hygiene: one logical change per commit, imperative
  subject ≤ 72 chars, body explains *why*. Reference the ticket. Never
  commit generated state, plan files, or `.terraform/`.
- **[SHOULD]** Module releases use semantic version tags
  (`vMAJOR.MINOR.PATCH`).

---

## 13. Documentation

- **[MUST]** Every module: `README.md` covering purpose, requirements,
  providers, inputs, outputs, and a minimal usage example.
- **[SHOULD]** Generate the inputs/outputs/providers sections with
  `terraform-docs` and keep them in sync via pre-commit.
- **[SHOULD]** Use absolute links in READMEs so they render correctly on
  the Terraform Registry.
- **[SHOULD]** Each `examples/<name>/` directory ships its own `README.md`.
- **[MAY]** Architecture diagrams (Mermaid in-repo, or external tools like
  cloudcraft) live in `docs/`.

---

## 14. Definition of Done (per module / per change)

A change is **not** done until every **[MUST]** item is ticked. **[SHOULD]**
items must also be ticked or explicitly waived by the reviewer with a
documented reason.

- [ ] **[MUST]** `terraform fmt -recursive` produces no diff.
- [ ] **[MUST]** `terraform validate` passes in every affected directory.
- [ ] **[SHOULD]** `tflint --recursive` clean.
- [ ] **[MUST]** Security scan (`tfsec`/`checkov`/`trivy config`) clean —
      no new high/critical findings.
- [ ] **[SHOULD]** `terraform test` passes; new behaviour has a new test.
- [ ] **[SHOULD]** At least one `examples/` directory exercises the change
      end-to-end (apply + destroy).
- [ ] **[MUST]** `terraform plan` reviewed for every target environment;
      no unintended destroys, no drift.
- [ ] **[MUST]** Variables and outputs have `description` and explicit
      `type`; new sensitive values marked `sensitive = true`.
- [ ] **[MUST]** Stateful resources have `prevent_destroy = true`.
- [ ] **[MUST]** `required_version` and `required_providers` updated;
      `.terraform.lock.hcl` committed.
- [ ] **[SHOULD]** `README.md` regenerated via `terraform-docs`; examples
      updated.
- [ ] **[MUST]** No secrets, AMI IDs, account numbers, region strings, or
      environment-specific values hardcoded.
- [ ] **[SHOULD]** Commit messages follow conventional style; PR
      description links the ticket and includes the plan summary.
- [ ] **[SHOULD]** Module tag bumped (semver) if behaviour or interface
      changed.

---

## 15. Anti-Patterns (reject on review)

- **[MUST NOT]** Local state files; `.tfstate` committed to git.
- **[MUST NOT]** Hardcoded AMIs, account IDs, region strings, secrets.
- **[MUST NOT]** `apply` from a developer laptop against shared state.
- **[MUST NOT]** Skipping pre-commit, bypassing required CI checks
  (`--no-verify`, force-merge).
- **[MUST NOT]** Missing `description` on a variable or output.
- **[SHOULD NOT]** Terraform workspaces used to model environments.
- **[SHOULD NOT]** `main.tf` files exceeding a few hundred lines without
  logical splits.
- **[SHOULD NOT]** Modules wrapping a single resource with no added value.
- **[SHOULD NOT]** `count`/`for_each` chosen by coin flip; conditional
  resources gated on `length()` instead of a boolean.
- **[SHOULD NOT]** Inline shell scripts inside `user_data` instead of
  `templatefile()`.
- **[AVOID]** Stacked ternaries; computation that belongs in `locals`
  smeared across arguments.
- **[AVOID]** Repeating the resource type in the local name
  (`aws_instance.web_instance`).
