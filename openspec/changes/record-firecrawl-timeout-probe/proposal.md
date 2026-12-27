# Proposal

## Why

The framework-benchmark record `evidence/benchmarks/2026-12-27-web-ingest-gate-framework-benchmark-v3.json`
records that the `firecrawl` ten-page crawl exceeded the 45 s client deadline twice, and its limits
leave open whether the cause is the Firecrawl image or the network. A probe run on 2026-12-27
(host ticket 84783) measured both; its result exists only in local scratch.

## What Changes

- Add `evidence/benchmarks/2026-12-27-firecrawl-timeout-probe.json` (schema
  `web-ingest-gate-firecrawl-timeout-probe-v1`): the probe method, direct-network baseline,
  Firecrawl scrape and crawl timings with a 180 s deadline, container CPU peak samples, finding
  and limits.

It records observations only; the benchmark runner, deadline, v3 record and product contract are
unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None (`skip_specs: true`).

## Impact

- Adds one redacted JSON evidence file under `evidence/benchmarks/`.
