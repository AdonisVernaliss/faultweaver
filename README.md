# Faultweaver

A local-first Web & API penetration-testing workspace for tracing authorized
traffic through manual verification, evidence, retesting, and reporting.

[![CI](https://github.com/AdonisVernaliss/faultweaver/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/AdonisVernaliss/faultweaver/actions/workflows/ci.yml?query=branch%3Amain)

The [v1.0.0-rc.2 pre-release](https://github.com/AdonisVernaliss/faultweaver/releases/tag/v1.0.0-rc.2)
adds offline authorization test suites and comparisons between saved runs.

[Quick Start](#quick-start) · [Workflow](#core-workflow) ·
[Documentation](#documentation) · [Changelog](CHANGELOG.md) · [Security](SECURITY.md)

![Test suites comparing two synthetic billing builds, with one regression and one recovery](docs/images/release-comparison.png)

*The current workspace comparing two saved runs. Four cases have comparable
evidence across both builds. All screenshots use synthetic data.*

## What is Faultweaver?

Faultweaver gives security testers one local workspace for captured HTTP traffic,
identity-aware comparisons, and the evidence behind an assessment. It connects
requests to Findings and their retests without treating an automated observation
as proof of a vulnerability.

You control scope, replay, confirmation, and the final report. Use it only on
systems you own, systems you are explicitly authorized to test, or local training
labs. It is a single-operator application, not a hosted service or an autonomous
exploitation tool.

## Core workflow

Scope → Traffic → Attack Surface → Replay / Identity Analysis → Candidate →
Finding → Evidence → Attack Chain → Retest → Report

Importing traffic does not send it. A Candidate needs manual verification before
promotion; Attack Chains and report conclusions are written by the operator.
See the [first assessment walkthrough](docs/getting-started.md#first-assessment).

## Features

- **Discovery** — bounded anonymous URL baselines; inert HAR, cURL, raw HTTP,
  and OpenAPI imports; distinct observed and declared Attack Surface entries.
- **HTTP Analysis** — searchable Request Explorer, deliberate scoped replay,
  normalized response comparison, and structured JSON diffs.
- **Identity & Authorization** — engagement-scoped authentication contexts,
  cross-identity comparisons, and a matrix that distinguishes observed results
  from untested combinations.
- **[Test suites](docs/getting-started.md#authorization-test-suites)** — saved
  access expectations, ownership and content reviews, coverage, and immutable
  runs evaluated offline against recorded responses.
- **[Release comparisons](docs/getting-started.md#compare-releases)** — compare
  two saved runs, review regressions and recoveries, and identify cases with
  changed policies or missing fresh observations.
- **Findings & Evidence** — reviewed Candidates, operator-authored Findings,
  immutable redacted snapshots, stable identifiers, and lifecycle history.
- **Attack Chains** — ordered Finding and intermediate steps, linked Evidence,
  explicit validation, and non-destructive archival.
- **Retesting** — separate verification attempts with their own outcomes,
  operator notes, and Evidence; original records remain available.
- **Professional Reporting** — editable drafts and immutable revisions exported
  as offline HTML, Markdown, or schema-versioned JSON.
- **Local Security** — SQLCipher database storage, independently supplied keys,
  backend-enforced scope, bounded networking, and recognized-secret redaction.

## Screenshots

<details>
<summary>Explore five workspace views from v1.0.0-rc.1</summary>

### Assessment overview

![A bounded assessment of the synthetic Northstar Billing application](docs/images/overview.png)

### Request Explorer

![Request Explorer with captured requests and a redacted Authorization header](docs/images/request-explorer.png)

Inspect captured traffic alongside request details, then choose whether to replay,
compare identities, or preserve Evidence.

### Authorization matrix

![Authorization matrix showing observed responses and explicitly untested identity combinations](docs/images/authorization-matrix.png)

Review recorded responses by route and identity. An empty cell means **not tested**,
not allowed or denied.

### Findings

![A synthetic Finding with operator-written impact, reproduction steps, and a retest outcome](docs/images/finding-detail.png)

Keep impact, reproduction, remediation, and retest outcomes with the confirmed issue.

### Attack Chains

![A complete three-step operator-authored Attack Chain linking two synthetic Findings](docs/images/attack-chain.png)

Explain how confirmed issues relate through an ordered path. Faultweaver does not
infer chains or execute their steps.

</details>

## Quick Start

**Upgrading from RC1?** Stop the API, back up the encrypted database and keep
the original key separately. Follow the [upgrade instructions](docs/secret-storage.md#upgrading-encrypted-storage)
and skip `init-key`. Older plaintext databases require [offline conversion](docs/secret-storage.md#legacy-migration).

For a fresh installation on macOS or Linux, install Docker with Compose,
Python 3.13, `uv` and `make`. Docker provides Node.js.

Extract the [RC2 source archive](https://github.com/AdonisVernaliss/faultweaver/releases/download/v1.0.0-rc.2/faultweaver-1.0.0-rc.2.tar.gz)
and open its root directory, or use Git to check out the published tag.

```bash
git clone https://github.com/AdonisVernaliss/faultweaver.git
cd faultweaver
git switch --detach v1.0.0-rc.2
```

For a new database, initialize the key once and start the services.

```bash
uv sync --locked --project backend --all-groups
export FAULTWEAVER_KEY_PROVIDER=file
export FAULTWEAVER_MASTER_KEY_FILE="${FAULTWEAVER_MASTER_KEY_FILE:-$HOME/.local/share/faultweaver-keys/master.json}"
uv run --project backend faultweaver-storage init-key && make up
```

Open **http://localhost:5173**. Create an Engagement, add exact authorized scope,
then import traffic or start a bounded baseline. The web workspace and API bind
only to loopback; the encrypted database is retained in a Docker volume.

The key must stay outside every Git repository and data volume. Back it up
separately: **key loss is unrecoverable**. `init-key` is a one-time operation and
never replaces an existing key. On later starts, restore the same environment
variables and run `make up`. `make down` stops services without deleting data.

For an optional practice target, run `make demo-up`. **Northstar Billing is
intentionally vulnerable** and disabled by default. Use `http://demo:8088/` as
scope when the API runs in Docker; its browser view is at
http://127.0.0.1:8088. Keep it local. See the
[demo guide](docs/demo-saas.md) for public synthetic identities and the workflow.

## Tested compatibility

Validated locally against these independent training applications **for the
documented workflows**, not every challenge, lesson, vulnerability, or version:

- [OWASP Juice Shop 20.2.0](docs/compatibility/juice-shop.md)
- [DVWA 2.5](docs/compatibility/dvwa.md)
- [OWASP WebGoat 2026.4](docs/compatibility/webgoat.md)
- [OWASP Mutillidae II 2.12.8](docs/compatibility/mutillidae.md)

Each matrix records validated, partial, and unexercised capabilities. The labs
are opt-in, loopback-only, and separate from normal startup and CI.

## Security model

Faultweaver trusts one local operator. It has **no workspace login or multi-user
isolation** and is not supported on a shared network or the public internet.

The backend checks exact URL scope before outbound requests and each redirect.
The crawler uses bounded anonymous GET requests; it does not submit forms or
execute JavaScript. Imports are parsed as data, and Findings require manual
confirmation.

Sensitive database state is encrypted using SQLCipher, with key material supplied
separately. This protects a copied database without its key, not a compromised
running backend or host. Redaction recognizes common credentials; arbitrary
application data and operator prose may still be confidential. Downloaded reports
leave encrypted storage and must be reviewed before sharing.

Read [SECURITY](SECURITY.md) and [storage, key backup, and recovery](docs/secret-storage.md)
for the full boundaries.

## Reporting

Write the executive summary, scope, methodology, limitations, and conclusion;
select Findings, Evidence, Attack Chains, and Retests; then preserve a revision.
Later edits do not change that revision's captured content.

- **HTML** — standalone, offline report with print styles and no external assets.
- **Markdown** — portable text for review and downstream editing.
- **JSON** — schema-versioned canonical assessment data.

![A standalone synthetic assessment report with executive summary and authorized scope](docs/images/report-preview.png)

*A preserved report revision, readable without the running workspace.*

See the [reporting guide](docs/reporting.md) for draft, revision, and export behavior.

## Documentation

- [Getting started](docs/getting-started.md) — first assessment and native development.
- [Baseline assessments](docs/baseline-assessments.md) — crawler bounds and passive checks.
- [Architecture](docs/architecture.md) — data model, imports, and service boundaries.
- [Reporting](docs/reporting.md) — report composition and immutable revisions.
- [Secret storage](docs/secret-storage.md) — providers, backups, loss, and migration.
- [RC2 validation report](https://github.com/AdonisVernaliss/faultweaver/releases/download/v1.0.0-rc.2/VALIDATION.md) — GitHub Actions, browser checks and the RC1 upgrade.
- [Release readiness](docs/release-readiness.md) — local audit scope, tested runtimes and recovery checks.
- [Northstar Billing](docs/demo-saas.md) — intentionally vulnerable local demo.
- [Security policy](SECURITY.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)

## Limitations

- One trusted local operator; no built-in authentication or public deployment support.
- URL scope is not DNS pinning or an egress firewall.
- No promise of complete vulnerability coverage. Discovery does not execute
  JavaScript, authenticate, or submit forms; cURL import supports a bounded subset.
- Exports are confidential plaintext. Redaction is not a general PII classifier.
- No key rotation or recovery after key loss; encryption does not protect an unlocked host.
- Browser coverage varies by build. See the [tested platforms](docs/release-readiness.md#browser-coverage).
- Validation is bounded, not enterprise-scale or independent security certification.
- No native PDF exporter; HTML provides print styles for external printing.

## Development / validation

FastAPI, SQLAlchemy, and SQLCipher form the backend; SvelteKit and TypeScript
form the frontend. For native development, use Python 3.13, `uv`, and Node.js
22.17 or later within the 22.x series. CI uses Python 3.13 and Node.js 22.
The [release checks](docs/release-readiness.md) list the exact runtimes tested.

```bash
make install
make validate
```

Locked installs, Ruff checks, backend/demo tests, Svelte/TypeScript checks,
frontend tests, and the production frontend build run without lab traffic.
Run `make audit` separately to check the locked packages against OSV and npm.
This requires network access and a version of `uv` with the `audit` command.
External compatibility runners are separate, explicit `make compatibility-*`
commands documented in their matrices. See
[native development](docs/getting-started.md#native-development) for API/web startup.
