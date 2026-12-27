# Design

## Context

`web-ingest ingest` matches a request against `system/policies/authorized-workloads.json` on
canonical URL, purpose, mode, `max_pages` and a timeout within the entry's bound. The declaration
has so far listed only the three workloads reviewed for runtime validation:
`static-example-domain`, `browser-quotes-js` and `crawl-quotes`.

`src/web_ingestion/validation.py` defines `WORKLOAD_IDS` with those three ids and
`load_workloads` refuses any declaration whose workload set differs from it
(`authorized workload set drifted`). That equality was written when the declaration had only
those entries. With a named consumer adding an admitted target, the runtime-validation suite must
still require its three reviewed workloads while accepting other authorized workloads.

## Goals / Non-Goals

Goals: admit the named consumer's first workload without weakening the reviewed runtime-validation set.
Non-goals: no change to admission matching, receipts, signatures, the consumer repository, or the
reviewed runtime-validation evidence format.

## Decisions

- Add `recruitment-spark-releases` to the declaration with the fields in the proposal's admission
  packet. The `purpose` string is the exact string a caller must pass, because workload matching
  compares purpose exactly.
- Change `load_workloads` to require `WORKLOAD_IDS` is a subset of the declaration's ids, raise
  `authorized workload set drifted` when one of the reviewed ids is missing, and return only the
  reviewed entries in declaration order. The evidence record's `authorized_workloads` therefore keeps
  describing the reviewed validation set.
- Document the boundary in `docs/reference/runtime-validation.md`.

### Alternatives

- Keeping the equality check and listing the new workload outside the declaration was rejected:
  `ingest` reads only this declaration, and a second list would be a parallel authority.
- Running the new workload inside `validate-workloads` was rejected: its evidence record and
  receipt assertions are specific to the three reviewed routes, and the new workload is a consumer
  admission, not a runtime-validation fixture.

## Risks / Trade-offs

- A purpose text mismatch refuses the request: the consumer must pass the declaration's exact
  purpose string. Mitigated by sending the exact invocation to the consumer.
- The static fetch of the official page depends on the public site staying reachable and on its
  robots.txt; a refusal writes a refusal receipt and is not retried.

## Migration Plan

No data migration. The new workload is additive; existing requests and the reviewed set are unchanged.
