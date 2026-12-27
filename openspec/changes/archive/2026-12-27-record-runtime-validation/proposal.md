# Proposal

## Why

The last runtime-validation evidence (`2026-12-24-controlled-web-ingestion-runtime-validation.json`)
predates the admission-contract enforcement of DR-0007 and the admission of the first consumer
workload `recruitment-spark-releases`. The reviewed workflow requires a body-redacted evidence
record produced by `web-ingest validate-workloads` against the current declarations.

## What Changes

- Add `evidence/verification/2026-12-27-web-ingest-gate-runtime-validation.json`, the record written
  by `web-ingest validate-workloads` on `229dbe0` (schema
  `web-ingest-gate-runtime-validation-v3`, `policy_version`
  `3657a28dd04e9806c1cca3bd36214263727f5b5acb6266f498f47e45e192948f`).

It records the three reviewed workloads (`static-example-domain`, `browser-quotes-js`,
`crawl-quotes`) with their signed receipts, promotion and sinkless bridge state, isolation check,
cleanup counters (all zero) and the reviewed image identities. No policy, schema, code or
documentation changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None (`skip_specs: true`).

## Impact

- Adds one redacted JSON evidence file under `evidence/verification/`.
- The reviewed workload set and admission behavior are unchanged.
- Out of scope: a framework benchmark rerun.
