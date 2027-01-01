# Changelog

## [1.0.0-rc.2] - 2026-12-31

The second release candidate adds offline authorization suites and comparison
of saved runs. Before upgrading from RC1, back up the encrypted database and
keep the existing key separately. See the [upgrade instructions](docs/secret-storage.md#upgrading-encrypted-storage).

### Added

- Release comparisons for saved test runs. Optional build labels, per-case
  changes, evidence links, and coverage deltas keep regressions separate from
  policy edits, identity changes, and reused responses.
- Schema `0010` adds an optional release label to run history. Existing runs
  keep their original snapshots.
- Authorization Testing 2.0 and Test suites. Set expectations per request and
  identity, review resource ownership and response content, and preserve offline
  results with coverage and links to the exact observations used.
- Schema `0009` adds engagement-scoped suites and run history. Existing requests,
  findings, retests and report revisions remain unchanged.
- `make audit` checks the locked Python and frontend packages against OSV and npm.

### Changed

- Updated workspace navigation, responsive panels, dialogs, keyboard focus and
  locally hosted IBM Plex fonts for desktop, tablet and phone layouts.
- Updated SvelteKit, adapter-node, Vite, certifi and OpenTelemetry API to
  address dependency advisories.
- Pinned the checkout, Node.js and uv setup actions to revisions that run on
  Node.js 24. The frontend still builds and runs on Node.js 22.

### Fixed

- Older databases upgrading through `0005` now preserve UTC timestamps without
  relying on the deprecated SQLite datetime adapter.

## [1.0.0-rc.1] - 2026-10-08

First public release candidate. Intended for one trusted local operator performing
explicitly authorized assessments; not a stable release or a hosted service.

### Added

- Engagement-scoped URL baselines, bounded anonymous discovery, and inert raw
  HTTP, HAR, cURL, and OpenAPI imports.
- Request Explorer, observed and declared Attack Surface entries, scoped replay,
  identity-aware response comparison, and an authorization matrix.
- Reviewed Candidates, manual Findings, immutable Evidence, operator-authored
  Attack Chains, and separate Retests with preserved verification history.
- Report drafts, stable identifiers, immutable revisions, and offline HTML,
  Markdown, and schema-versioned JSON exports.
- Optional Northstar Billing demo and documented workflow compatibility with
  Juice Shop 20.2.0, DVWA 2.5, WebGoat 2026.4, and Mutillidae II 2.12.8.

### Security

- SQLCipher-protected database storage with separately supplied local keys,
  explicit legacy migration, and fail-closed handling of missing or incorrect keys.
- Backend-enforced URL scope and redirect checks, conservative automation,
  credential redaction, Evidence ownership checks, and bounded imports.
- Escaped offline reports, restrictive content security policies, allowlisted
  build inputs, and synthetic test keys independent of operator storage.
- Private vulnerability reporting through the repository's Security tab.

### Changed

- Added public Docker setup instructions, storage recovery guidance, synthetic
  screenshots, reporting documentation, and explicit operational limitations.
- Corrected selection races and accelerated exact response text comparisons
  without changing matching results or Candidate thresholds.

[1.0.0-rc.2]: https://github.com/AdonisVernaliss/faultweaver/releases/tag/v1.0.0-rc.2
[1.0.0-rc.1]: https://github.com/AdonisVernaliss/faultweaver/releases/tag/v1.0.0-rc.1
