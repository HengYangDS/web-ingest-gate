# Proposal

## Why

`request.timeout_seconds` is the request's declared timeout, recorded as `budget.timeout_seconds`
on the receipt. In `preflight` the gate's own sequence treats it per fetch: the robots.txt fetch
and the TDM file fetch each get `min(15.0, timeout_seconds)`, the crawl-delay check compares
against the full timeout, the page fetch gets `timeout_seconds - delay`, and the final-origin TDM
fetch after a redirect gets the full timeout again. A slow robots.txt or TDM file fetch therefore
does not reduce the page budget, and a crawl delay that still fit before the TDM fetch can sleep
past the request timeout. The crawl-delay change recorded this as a known limit.

## What Changes

- `preflight` measures one deadline from its start. The robots.txt fetch and the TDM file fetch
  receive `min(15.0, remaining)`; the crawl delay is checked against the remaining budget before
  the TDM fetch and checked again before sleeping, refusing under `robots` with reason
  `crawl_delay_exceeds_timeout` when it no longer fits; the page fetch receives the remaining
  budget minus the wait; the final-origin TDM fetch of a cross-origin redirect receives the
  remaining budget.
- `IngestionController` takes a keyword `clock: Callable[[], float] = time.monotonic` so tests
  measure the budget without real sleeping.
- The controller calls `record_request_refusal` imported from `staging` directly and keeps a compact `_refuse`
  (both changes keep `controller.py` within the 500-line ceiling).
- `docs/reference/contracts.md` and `CHANGELOG.md` state the single preflight deadline.

Not changed: the page-level robots and TDM checks of browser or crawl pages after the adapter
call keep their own per-check budgets; the Firecrawl adapter call keeps its own timeout;
refusal stages and reasons, receipt fields and schemas.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/controller.py`, `tests/contract/test_robots_crawl_delay.py`,
`docs/reference/contracts.md`, `CHANGELOG.md`.
