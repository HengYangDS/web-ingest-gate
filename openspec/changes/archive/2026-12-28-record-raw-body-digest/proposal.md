# Proposal

## Why

The 2026-12-26 expert committee recommended that a receipt record both the raw response digest
and the extracted-content digest (recommendation 2), and the same gap is recorded in the ranked
risks of 2026-12-27: `content_sha256` is over extracted text, so a receipt does not pin the raw
HTTP bytes the text came from. The raw body is not persisted, but its digest can be.

## What Changes

- A static-route staging and promotion receipt records `raw_body_sha256`, the SHA-256 of the raw
  HTTP response body bytes the static extractor read. Browser and crawl receipts omit the field
  because the Firecrawl adapter returns extracted text and no raw bytes.
- The stage and promotion receipt schemas gain the optional field; the static route records it
  and the existing `content_sha256` keeps naming the extracted content.

Not changed: the canonical receipt for browser and crawl routes, the policy declarations
(`policy_version` does not change), the DSSE mapping, refusal receipts, the bridge and the runtime.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The schemas and references state the contract; `skip_specs: true` applies.

## Impact

`src/web_ingestion/controller.py`, `system/schemas/stage-receipt.schema.json` and
`promotion-receipt.schema.json`, `docs/reference/contracts.md`, `CHANGELOG.md` and tests.
