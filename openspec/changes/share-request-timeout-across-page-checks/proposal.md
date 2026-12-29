# Proposal

## Why

The preflight fetch sequence shares one `request.timeout_seconds` deadline, but the page-level
robots and TDM checks of browser or crawl pages after the adapter call do not: each page's
robots.txt fetch receives `min(15.0, timeout_seconds)` and its TDM file fetch receives
`timeout_seconds` again, so a slow robots.txt fetch does not reduce the TDM budget of the same
page. The preflight-deadline change recorded this as a known limit.

## What Changes

- Each browser or crawl page's page-level checks share one deadline of `request.timeout_seconds`
  measured from the start of that page's checks. The page's robots.txt fetch receives
  `min(15.0, remaining)`; its TDM file fetch receives `remaining` (still capped at 15 seconds by
  `page_tdm_decision`), so a slow robots.txt fetch leaves less time for the page's TDM fetch.
- `docs/reference/contracts.md` and `CHANGELOG.md` state the per-page shared deadline.

Not changed: the preflight deadline; the Firecrawl adapter call and its own timeout; the
per-page independence (each page's checks start their own deadline); refusal stages and reasons,
receipt fields and schemas.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/controller.py`, `tests/contract/test_refusal_receipts.py` or
`tests/contract/test_tdm_refusal_receipts.py`, `docs/reference/contracts.md`, `CHANGELOG.md`.
