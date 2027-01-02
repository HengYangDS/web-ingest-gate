# Design

## Context

`system/schemas/` holds `ingestion-policy`, `authorized-workloads`, `routing`, `stage-receipt`,
`promotion-receipt`, `refusal-receipt`, `bridge-manifest` and `evidence` schema files.
`contracts.md` names those eight kinds. The topology table names four. The table is the
architecture view of the same directory, so it lists the same set.

## Goals / Non-Goals

Goal: the `system/schemas/` row lists every tracked schema kind.

Non-Goals: changing contracts, schemas or other rows.

## Decisions

- Name the eight kinds in the wording `contracts.md` uses, so both documents agree.

## Risks / Trade-offs

- Prettier rewraps the table padding when the cell grows; only whitespace changes beside the cell's
  text.

## Migration

None.
