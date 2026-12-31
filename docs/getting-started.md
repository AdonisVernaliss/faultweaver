# Getting started

Start the local workspace using the [Docker Quick Start](../README.md#quick-start).
Faultweaver is for one trusted operator assessing systems they own or are
explicitly authorized to test. Do not expose the workspace or vulnerable demo
to a shared network or the internet.

## First assessment

1. Create an **Engagement** and add exact authorized scope: scheme, hostname,
   port, and path prefix. Discovery never expands authorization.
2. Open **Assessment Runs → New Baseline**, enter an in-scope URL, and review the
   page, depth, request, rate, and timeout limits before starting. The crawler
   sends only anonymous GET requests.
3. Review Discovered Surface, Requests, Observations, Candidates, and Warnings.
   Stop preserves partial work; a process restart marks interrupted runs Stopped
   rather than resuming traffic automatically.
4. Open **Attack Surface → Import Traffic** to preview raw HTTP, HAR, cURL, or OpenAPI data.
   Review the redacted summary before importing. No traffic is sent by import.
5. Inspect observed and declared endpoints in **Attack Surface**, then use
   **Requests** to search and inspect individual transactions.
6. Select **Replay** only when you intend to send the request. Add explicit
   **Identity** contexts for authorized credentials and use **Compare identities**
   where relevant. Review saved results in **Auth matrix**; untested cells are
   not authorization decisions.
7. Verify a **Candidate** manually before promotion. Write the Finding's impact,
   reproduction steps, and remediation; automated reasoning is not copied into
   the final prose.
8. Preserve redacted request, replay, comparison, or note **Evidence**. Snapshots
   are immutable even if their source changes later.
9. If confirmed issues form a meaningful path, author an **Attack Chain** with
   ordered Finding/intermediate steps, Evidence links, and resulting impact.
   Validation records the operator's review; it does not execute the chain.
10. Record **Retests** separately with their outcome and Evidence. Do not overwrite
    original verification records or imply a fix that has not been observed.
11. Open **Report**, author conclusions and limitations, review the selected
    Findings/chains, and preserve a revision. Download HTML, Markdown, or JSON
    from that revision. Treat every export as confidential plaintext.

For a synthetic practice assessment, use the optional
[Northstar Billing demo](demo-saas.md). When the backend runs in Compose, its
target address is `http://demo:8088/`, not the host browser's loopback address.

## Authorization test suites

1. Open **Test suites → New suite** and name a set of expectations for the
   current engagement. Each suite holds up to 200 cases.
2. Choose **Add case** or select **＋ Expectation** in **Auth matrix**. Each
   case binds one original request to one identity. The short request ID
   distinguishes separate requests with the same method and path.
3. Choose **Allow** (HTTP 2xx) or **Deny** (401 or 403). Optionally require
   one exact status. Select 404 explicitly for a policy that hides a resource.
   Set ownership or write a content check when status alone is insufficient.
   Keep secrets out of names and descriptions.
4. Review the preview. **Refresh** reads the latest saved observations.
   **Record run** opens any required content reviews with the redacted response
   body. Check the stated condition and ownership before marking a match.
   **Save run** preserves the result. These steps make no requests to the
   application under test.
5. Select a saved run in **Run history** to inspect its policy, capture times,
   results and links to the original observations. Each new evaluation starts
   with fresh review decisions. Edits and archival preserve previous runs.

| Result | Meaning |
| --- | --- |
| Pass | The status matched and any required content review was confirmed. |
| Fail | A comparable status or the reviewed content differed from the expectation. |
| Inconclusive | Review is pending, the identity changed, the request was edited or redirected, the response is incomplete, or the HTTP status is ambiguous. |
| Not tested | No observation exists for the pair, or its identity or request is unavailable. |

Coverage is the percentage of declared cases with a Pass or Fail. It is zero
for an empty suite. A saved run evaluates existing data, so check the capture
times before drawing conclusions about a new release. A mismatch needs manual
investigation. Recording a run never creates Candidates, Findings or Retests.

## Compare releases

1. Under **Test suites → Record run**, enter an optional release or build
   label such as `2.4.1`. The label describes the application under test.
   The suite version tracks changes to the test definitions.
2. Once the same suite has two saved runs, choose **Compare runs**. From
   the preview, the two latest runs are selected. From a saved run, the
   comparison includes that run and its predecessor, or the next run if
   you selected the oldest one.
3. Choose an earlier **Baseline run** and a later **Current run**. Filter
   the outcomes and open either HTTP status to inspect its recorded response.
   Older runs without labels remain selectable by number and time.

Each pair must refer to the same original request ID and identity ID. A
**Regression** is a Pass followed by a Fail. **Recovered** is a Fail followed
by a Pass. **Still failing** and **Still passing** are repeat outcomes.
All four require unchanged expectations and identity context, two conclusive
results, and a distinct response captured after the baseline run was saved.
Saving a new label alone does not refresh the underlying observations.

The other rows explain why a case cannot be compared. An edited policy or
identity, missing decision, or reused observation is shown separately. A new
import with a different original ID is a separate case even if its path
matches. **Comparable** uses the union of both case lists as its denominator.
Coverage change is the difference in percentage points between each run's
own coverage, so adding or removing cases can change it.

## Import boundaries

- **Raw HTTP** accepts a request line, headers, and optional body relative to a
  supplied base URL.
- **HAR 1.2** retains transactions, duplicate headers, timings, redirects, and
  textual or valid UTF-8 base64 bodies. Malformed entries are reported separately;
  binary bodies are represented as omitted.
- **cURL** parses a common browser-copy subset, including method, headers,
  cookies, data, JSON, GET query data, quoting, and multiline input. Commands are
  never executed. File reads, shell expansion, and execution/network-control
  options are rejected or warned about.
- **OpenAPI 3.0/3.1** accepts JSON or safe YAML. Supported internal references
  are resolved; external references remain warnings and are never fetched.
  Declared servers are not contacted, and schemas do not generate requests.

Defaults are 10 MB per document, 5,000 records, and 1 MB per captured request or
response body. Concrete observed paths are not guessed into templates; a matching
OpenAPI declaration must supply that evidence. See [architecture](architecture.md).

## Native development

Use Python 3.13, `uv`, and Node.js 22.x (22.17 or later). The files
`backend/.python-version` and `frontend/.nvmrc` declare the tested major versions.

```bash
make install
```

For a fresh installation using the native OS key store, with no file-provider
environment overrides configured:

```bash
uv run --project backend faultweaver-storage init-key
```

Then run the API and frontend in separate terminals:

```bash
uv run --project backend uvicorn faultweaver.app:app --reload
```

```bash
npm run dev --prefix frontend
```

Open http://localhost:5173. The frontend proxies `/api` to
http://localhost:8000. Encrypted native state is stored in `data/faultweaver.db`;
it is separate from the Compose volume. Startup never creates a missing key or
silently opens a legacy plaintext database. See
[key providers and migration](secret-storage.md) before changing storage mode.

Run all normal validation with `make validate`, or focused checks:

```bash
make backend-lint backend-test
make demo-lint demo-test
make frontend-check frontend-test frontend-build
```

Compatibility labs are intentionally vulnerable external applications and remain
opt-in. Their matrices describe exact versions, local isolation, commands, and
coverage limits; they are not part of normal CI.
