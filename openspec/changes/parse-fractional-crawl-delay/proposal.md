# Proposal

## Why

`evaluate_robots` reads `Crawl-delay` through `urllib.robotparser.RobotFileParser.crawl_delay`,
which accepts only whole decimal seconds. A site that declares a fractional delay such as
`Crawl-delay: 0.5` therefore parses as no delay, the gate waits nothing, and the receipt records
`crawl_delay_seconds: 0.0`. The earlier crawl-delay changes recorded this as a known limit.

## What Changes

- A `policy.parse_crawl_delay` helper reads the `Crawl-delay` directive from the robots.txt
  group that applies to the gate's user agent (the same group selection as `Content-Signal`:
  specific matching groups before `*`) and accepts whole or fractional decimal seconds; a
  malformed, negative or non-finite value is ignored.
- `evaluate_robots` uses that helper instead of `RobotFileParser.crawl_delay`, so the declared
  delay is recorded in `crawl_delay_seconds` and the existing crawl-delay waits (requested URL
  and redirect destinations) apply to fractional values too.
- `docs/reference/contracts.md` and `CHANGELOG.md` describe the fractional parsing.

Not changed: the wait rules themselves, `robots.respect_crawl_delay`, refusal reasons and
stages, `policy_version`, receipt fields and schemas, Firecrawl page throttling.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/policy.py`, `tests/contract/test_robots_crawl_delay.py`,
`docs/reference/contracts.md`, `CHANGELOG.md`.
