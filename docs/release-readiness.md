# Release readiness

## Candidate 1.0.0-rc.2

RC2 builds on `549f734` and includes the dependency updates made after the
December 29 audit. The frontend uses `1.0.0-rc.2`. The Python package,
`/api/health` and newly generated report revisions use `1.0.0rc2`.
Previously generated reports retain their original application version.

For a clean checkout, run `make install`, `make validate` and `make audit`.
The [upgrade instructions](secret-storage.md#upgrading-encrypted-storage)
cover existing encrypted volumes and rollback.

## Local audit · 2026-12-29

**Local validation passed for a single trusted operator.**
The audit used an isolated copy of the working tree based on `v1.0.0-rc.1`
(`7e37ef7`), including the unreleased suite, comparison and interface changes.
The copy excluded local databases, keys, installed packages and build output.
The results below describe that snapshot before the RC2 version change.

## Checks

| Area | Result |
| --- | --- |
| Installation | Locked Python and npm installs on macOS arm64 with Python 3.13.5, uv 0.11.8, Node 22.23.1 and npm 10.9.8. |
| Validation | `make validate` passed. Ruff also checked the repository root. Svelte reported zero errors and warnings. The production Node build completed. |
| Tests | 203 backend, 5 demo and 53 frontend tests passed. After the timestamp fix, the combined backend and demo run passed all 208 tests. |
| Packages | The wheel installed in an isolated runtime without development dependencies. `uv pip check` passed. `make audit` reported no known advisories in the updated Python and npm dependency sets at check time. |
| Compose | API and web started on loopback with a separate file key and volume. The optional demo passed its health check. The web proxy and locally served fonts worked. Container runtimes were Python 3.13.11 and Node 22.23.3. |
| Compatibility | One documented workflow passed on each pinned local lab. The four checks ran separately from the standard test suite. |

The [Juice Shop](compatibility/juice-shop.md), [DVWA](compatibility/dvwa.md),
[WebGoat](compatibility/webgoat.md) and [Mutillidae](compatibility/mutillidae.md)
matrices describe the workflows and individual limits. These checks do not
exercise every feature of the labs or every suite outcome.

## Storage and recovery

On a fresh Docker volume, Chromium completed the first-run dialogs and
created an engagement, an explicit scope and an empty test suite. A new
browser session found all three after `make down` and `make up` with the
same volume and key.

The backend from the tag created an encrypted `0008` database with a synthetic
engagement, scope, imported request and report revision. Starting the installed
wheel with the original key upgraded it to `0010`. HTML, Markdown and JSON
exports matched byte for byte after upgrade and restart. A new labelled run
referencing the original request survived restart. SQLCipher integrity and
foreign-key checks passed.

The incremental test also saves two unlabelled runs at `0009` and verifies
their original snapshots and comparison after the `0010` upgrade. For existing
data, follow the [encrypted upgrade procedure](secret-storage.md#upgrading-encrypted-storage).

## Browser coverage

Chromium exercised the production build at widths from 320 to 1440 CSS pixels.
The 137 layout checks covered 12 populated views and run comparison. Separate
checks covered dialogs, keyboard navigation, focus return and empty views.

Safari 27.2 and Firefox 162.0.2 on macOS each completed 400 layout checks
at widths from 320 to 1440 CSS pixels. Safari measurements paused whenever
the test window was hidden. The browser and simulator checks used synthetic
data and a local test harness.

Xcode 26.6 simulators recorded 163 layouts on iOS 26.5 across iPhone 17 Pro
and iPad Pro 11-inch (M5). Both devices used Safari in portrait and
WKWebView in landscape. Separate WKWebView checks verified the run dialog
with the software keyboard open and after dismissal in both orientations
on both devices. Physical devices were outside this pass.

## Release checks

- Confirm the candidate commit passes hosted CI. Verify that the proposed
  tag points to the tested commit before publishing release notes.
- The [RC2 validation report](https://github.com/AdonisVernaliss/faultweaver/releases/download/v1.0.0-rc.2/VALIDATION.md)
  records two Python deprecation warnings. With the dependency updates after
  RC2, FastAPI imports `opentelemetry.logs` and Starlette's test client uses
  HTTPX2. The application continues to use HTTPX.
- Package audits cover known advisories in the selected dependency sets.
  Container OS packages and independent security certification are outside
  this review.
