# Proposal

## Why

`preflight` caches each redirect destination's robots decision by canonical URL. The destination
checker returns early for a cached URL, so the declared `Crawl-delay` is waited only the first
time a destination is evaluated: a redirect that returns to a destination already evaluated in
the same admission (including the requested URL, as a redirect loop does) requests it again with
no wait. The previous change recorded this as a known limit.

## What Changes

- The destination checker in `preflight` applies the cached decision's crawl delay before every
  destination request: for a cached destination it runs `crawl_delay_allowed` against the
  remaining request budget and sleeps the allowed delay, or refuses under `hop_robots` with
  reason `crawl_delay_exceeds_timeout` when the delay leaves no room.
- A cached destination's robots.txt and `Content-Signal` decision is still reused and not
  fetched or judged again.
- `docs/reference/contracts.md` and `CHANGELOG.md` describe the wait on every destination
  request.

Not changed: the robots evaluation of a new destination, the requested URL's pre-fetch wait,
refusal stages and reasons, receipt fields and schemas, Firecrawl page throttling.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/controller.py`, `tests/contract/test_robots_crawl_delay.py`,
`docs/reference/contracts.md`, `CHANGELOG.md`.
