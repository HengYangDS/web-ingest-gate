# Proposal

## Why

`docs/architecture/controlled-web-ingestion-topology.md` still describes the repository before
adoption: the benchmark runner is said to "become" tool-owned, the repository "should become an
ETHOS adopter", the delivery loop starts with the removed `ethos orient` command, the adoption
dry-run is said to report conflicts, and the migration strategy and acceptance list are written
as future work. The repository is an ETHOS adopter (DR-0001), the migration plan and history are
recorded, and the proof gates run the current acceptance.

## What Changes

- Section 6 names the `tools/benchmark/` comparison lane and the four retained evidence classes,
  including `evidence/claims/`.
- Section 7 states the current ETHOS adoption, the delivery loop without `orient`, the
  repository-owned gates and the no-vendoring boundary.
- Section 8 points to the implementation plan and the dated migration history instead of
  restating the migration steps.
- Section 9 states the current acceptance and points to the invariants and contracts.

Not changed: sections 1–5, the decision records, the plan and history records, and code.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`docs/architecture/controlled-web-ingestion-topology.md`.
