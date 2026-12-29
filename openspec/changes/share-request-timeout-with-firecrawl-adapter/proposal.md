# Proposal

## Why

The preflight fetch sequence now shares one `request.timeout_seconds` deadline, but the Firecrawl
adapter call for a browser or crawl request still receives a fresh full `timeout_seconds` in
`stage_with_firecrawl`. A request can therefore spend its whole timeout in preflight and still
run the adapter for another full timeout. The preflight-deadline change recorded this as a known
limit.

## What Changes

- `preflight` returns the time left in `timeout_seconds` as a fifth `Admitted` field
  (clamped at zero).
- `stage_with_firecrawl` runs preflight itself when no `admitted` value is supplied, refuses
  under `handler` with reason `request_timeout` before starting the topology when no time
  remains, and otherwise creates the Firecrawl client with the remaining budget instead of the
  full timeout. Topology startup is not counted against that budget.
- `docs/reference/contracts.md` and `CHANGELOG.md` state the adapter budget.

Not changed: page-level robots and TDM checks keep their per-page deadlines; the Firecrawl
client's own internal clock; refusal stages other than the new `handler` /
`request_timeout` case; receipt fields and schemas.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/controller.py`, `src/web_ingestion/runtime.py`,
`tests/contract/test_robots_crawl_delay.py`, `tests/unit/test_firecrawl_stage_budget.py`,
`docs/reference/contracts.md`, `CHANGELOG.md`.
