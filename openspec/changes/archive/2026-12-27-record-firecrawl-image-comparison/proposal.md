# Proposal

## Why

The Firecrawl timeout probe (`evidence/benchmarks/2026-12-27-firecrawl-timeout-probe.json`) left
unmeasured whether the old pinned API image `2.10.19` behaves differently from the current
`2.10.30` image. A comparison run on 2026-12-27 (host ticket 16602) measured both in one window.

## What Changes

- Add `evidence/benchmarks/2026-12-27-firecrawl-image-comparison.json` (schema
  `web-ingest-gate-firecrawl-image-comparison-v1`): the method, the per-variant timings (direct
  page fetch baseline, single-page scrapes, two ten-page crawls under a 180 s deadline, container
  CPU peaks), cleanup counters, finding and limits.

It records observations only; the benchmark runner, deadline, provenance, Compose projection and
the earlier probe record are unchanged. The old image was removed after the comparison.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None (`skip_specs: true`).

## Impact

- Adds one redacted JSON evidence file under `evidence/benchmarks/`.
