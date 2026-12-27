# Proposal

## Why

The last framework comparison (`evidence/benchmarks/2026-07-14-web-ingestion-framework-benchmark-v2.json`)
predates the admission-contract enforcement, the benchmark dependency group and the current pinned
Firecrawl image set (2.10.30, source tag v2.11.0). The repository keeps no current body-redacted
benchmark record.

## What Changes

- Add `evidence/benchmarks/2026-12-27-web-ingest-gate-framework-benchmark-v3.json`, the records of
  the five candidates across the three cases run on `41ee302` through
  `tools/benchmark/run_framework_comparison.py` (schema
  `web-ingest-gate-framework-benchmark-v3`): 15 primary records, the declared-repeat retry of the
  `firecrawl` crawl case, the per-candidate summary, decisions, toolchain and Firecrawl image
  identities, and limits.

No policy, schema, code or documentation changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None (`skip_specs: true`).

## Impact

- Adds one redacted JSON evidence file under `evidence/benchmarks/`.
- The benchmark runner, cases and admission behavior are unchanged; the v2 record stays as history.
