# Proposal

## Why

With `robots.respect_crawl_delay: true`, `preflight` waits the requested URL's declared
`Crawl-delay` before the page request and counts that wait against the request timeout. Each
redirect destination's robots decision is now evaluated before the destination request, and the
admitted receipt already records the destination's crawl delay, but the declared delay is not
applied before the destination's request goes out. The previous change recorded this as a known
limit.

## What Changes

- `policy.destination_robots` also decides the destination's crawl delay within the remaining
  request budget via `crawl_delay_allowed`; a delay that leaves no room refuses under
  `hop_robots` with reason `crawl_delay_exceeds_timeout`.
- `preflight`'s redirect-destination checker waits that delay before the destination request is
  made, inside the remaining request timeout. A destination already evaluated in the same
  admission is not evaluated or waited again.
- `docs/reference/contracts.md` and `CHANGELOG.md` describe the destination wait.

Not changed: the requested URL's pre-fetch wait, browser and crawl page throttling in the
Firecrawl adapter, fractional `Crawl-delay` parsing, `policy_version`, receipt fields and
schema declarations.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/policy.py`, `src/web_ingestion/controller.py`,
`tests/contract/test_final_origin_robots.py`, `tests/contract/test_robots_crawl_delay.py`,
`docs/reference/contracts.md`, `CHANGELOG.md`.
