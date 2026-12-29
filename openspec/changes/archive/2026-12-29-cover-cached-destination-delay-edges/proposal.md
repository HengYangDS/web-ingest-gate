# Proposal

## Why

The cached-destination crawl-delay change recorded two unverified boundaries: the cached-path
`delay == remaining` refusal (the equality boundary was exercised only at the preflight `robots`
stage) and `respect_crawl_delay: false` on a cache hit were not exercised through the
controller's cached-destination branch. A regression in that branch could pass the suite.

## What Changes

- Add `tests/contract/test_cached_destination_delay.py` with two contract tests: a redirect loop
  back to the cached requested URL refuses under `hop_robots` with
  `crawl_delay_exceeds_timeout` and the cached destination as `page_url` when its delay equals the
  remaining request budget; and with `robots.respect_crawl_delay` false the cached destination is
  not waited.
- No runtime code, receipt field, refusal stage or document change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`tests/contract/test_cached_destination_delay.py`,
`openspec/changes/cover-cached-destination-delay-edges/`.
