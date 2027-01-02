# Proposal

## Why

The `system/` table in `docs/architecture/controlled-web-ingestion-topology.md` describes
`system/schemas/` as "stage receipt, promotion receipt, bridge manifest, and evidence schemas".
The directory holds eight schema files: it also governs the ingestion policy, the authorized
workloads, routing and the refusal receipt. `docs/reference/contracts.md` already names all eight:
policy, authorized workloads, routing, staged receipt, promoted receipt, refusal receipt, bridge
manifest and evidence.

## What Changes

- Rewrite that one table cell to name the eight schemas, using the kinds `contracts.md` names.

Not changed: any other row of the table, any schema, or any other sentence.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`docs/architecture/controlled-web-ingestion-topology.md`.
