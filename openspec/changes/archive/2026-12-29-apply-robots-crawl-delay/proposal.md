# Proposal

## Why

`ingestion-policy.json` declares `robots.respect_crawl_delay: true`, and `evaluate_robots`
already parses the `Crawl-delay` directive into `crawl_delay_seconds`, which every receipt
records. Nothing reads the declaration: the gate fetches robots.txt, the TDM file and the page
back to back. The 2026-12-26 expert committee named this (「crawl_delay 解析后从未使用」) as an
open gap.

## What Changes

- `declarations.respect_crawl_delay()` reads `robots.respect_crawl_delay` (boolean) from
  `ingestion-policy.json`; the schema requires the field.
- When the declaration is true and the robots decision for the requested URL reports a positive
  crawl delay, `preflight` waits that many seconds before the page request and gives the page
  fetch the remaining `timeout_seconds`. A delay that leaves no room within the request timeout
  refuses admission under `robots` with reason `crawl_delay_exceeds_timeout` before the TDM file
  fetch.
- The wait is injected (`IngestionController(sleep=...)`) so tests record calls instead of
  sleeping.

Not changed: robots.txt and TDM file fetches still run before the wait; the final-origin
robots decision after a redirect has no later gate request to delay; browser and crawl pages
fetched by the Firecrawl adapter are not throttled by this wait (the gate has no hook in that
adapter); receipt fields, schemas and `policy_version` except the declaration schema required
list are unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/controller.py`, `src/web_ingestion/declarations.py`,
`system/schemas/ingestion-policy.schema.json`, `tests/contract/test_robots_crawl_delay.py`,
`docs/reference/contracts.md`, `CHANGELOG.md`.
