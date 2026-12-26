# Proposal

## Why

DR-0006 narrowed this repository to the admission gate and redacted-evidence contract for web
ingestion and recorded that current behavior falls short of that contract: the admission decisions
in a receipt are constants, the authorized-workload allowlist is not read on `ingest`, runtime
policy declarations are never read, crawled pages are not each admitted, receipts carry no issuer
identity and are accepted by `promote` on their fields alone. The expert committee of 2026-12-26
confirmed these gaps by reading the code and concluded the product's claimed value cannot stand
until the behavior is true. The owner chose to close the contract gaps first and then find a named
consumer.

## What Changes

- `ingest` admits a request only when it matches an entry of `system/policies/authorized-workloads.json`
  on canonical URL, purpose, mode, page budget and a timeout within the entry's bound; the receipt
  records `workload_id`. An unlisted request is refused with `workload_not_authorized`.
- Runtime policy comes from the reviewed declarations: `ingestion-policy.json` owns allowed schemes,
  allowed media types and user agent; `routing.json` owns modes, routes and per-mode page limits.
  The user agent becomes `WebIngestGate/1.0`, `application/pdf` leaves the allowed media types,
  `text/markdown` names adapter-extracted pages, and receipts record `policy_version`, a digest of
  the three declarations.
- Decisions in a receipt are real: robots.txt is fetched and evaluated before the page request;
  `robots_decision`, `robots_reason`, `robots_sha256`, `crawl_delay_seconds`, `policy_decision` and
  `policy_reason` record what was evaluated instead of constants.
- Every refusal at admission (allowlist, target, redirect, robots, content type, page budget,
  extraction) writes a body-redacted refusal receipt under `<stage-root>/refusals/` before the
  request is refused; a new `refusal-receipt` schema owns its shape.
- Crawl admits every returned page: each page is checked for target and robots on its own URL and
  staged as its own receipt (`page_index`, `pages_discovered`); a denied page produces a refusal
  receipt. The adapter contract returns the list of extracted pages.
- `request_id` identifies one execution (fresh per run) instead of a deterministic hash of the
  request; duplicate content is still detected by `content_sha256`.
- Receipts are signed by a per-stage-root Ed25519 issuer key (`issuer/ed25519.key`, public key
  beside it), carry `issuer_key_id` and `signature`, and validate with a new offline
  `web-ingest verify-receipt` command. `promote` verifies the signature and policy admission before
  promoting and re-signs the promoted receipt.
- Runtime dependencies drop the benchmark libraries (`crawl4ai`, `crawlee`, `scrapy`) to a
  `benchmark` dependency group; `cryptography` becomes a runtime dependency.
- Current-state reference documentation, schemas and the changelog state the contract as implemented.

Not changed: the package import name `web_ingestion`, the CLI name `web-ingest`, the existing
commands' argument form, `system/policies/authorized-workloads.json` entries, the Firecrawl
loopback runtime, the no-body persistence boundary, promotion confirmation, the sinkless bridge and
the recorded historical evidence.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The repository's own invariants are stated by DR-0006 and the schemas; `skip_specs: true`
applies.

## Impact

`src/web_ingestion/` (new `declarations.py` and `integrity.py`; changes in `contracts.py`,
`policy.py`, `controller.py`, `staging.py`, `adapters/firecrawl.py`, `runtime.py`, `validation.py`,
`cli.py`), `system/schemas/` (stage and promotion receipts, new `refusal-receipt`),
`system/policies/ingestion-policy.json`, `pyproject.toml`, `uv.lock`, `docs/reference/`,
`CHANGELOG.md`, `README.md` and the test suite. A consumer must present a request that matches an
authorized workload and read the per-page receipts from `stage_receipts`.
