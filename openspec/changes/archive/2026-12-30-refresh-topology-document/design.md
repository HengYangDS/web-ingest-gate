# Design

## Context

The topology document was written before the repository became an ETHOS adopter. DR-0001 records
the adoption; `.ethos/profile.toml` binds the profile and proof gates; the `ethos orient` command
no longer exists in the command plane; the framework comparison lane lives in `tools/benchmark/`;
and the migration is recorded in `docs/plans/2026-07-14-controlled-web-ingestion-topology-implementation.md`
and `docs/history/2026-07-15-topology-migration.md`.

## Goals / Non-Goals

Goals: make sections 6–9 of the topology explanation state the current repository and point to
their owners instead of carrying pre-adoption instructions.

Non-Goals: rewriting sections 1–5, the decisions, the plan, the history record, or code.

## Decisions

- Replace the benchmark, adoption and migration prose with current statements; cite DR-0001,
  the plan and the history record rather than repeating their content.
- State the delivery loop as `status -> plan -> prove -> land -> publish`, matching the ETHOS
  command plane.
- Replace the historical acceptance checklist with the current acceptance (ETHOS proof at the
  exact head plus the hosted GitHub Actions result) and a link to the contracts.

## Risks / Trade-offs

- Dropping the old acceptance checklist removes a historical summary from the explanation; it
  remains in Git history and the plan and history records hold the migration record.

## Migration

None.
