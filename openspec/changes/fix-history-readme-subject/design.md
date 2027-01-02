# Design

## Context

The rename Change `rename-to-web-ingest-gate` (2026-12-26) moved the current documentation
subjects to `web-ingest-gate:*`; its design decision 3 says so, and `docs/evidence/README.md`
changed in the same commit. `docs/history/README.md` was missed and still reads
`controlled-web-ingestion:history`. DR-0006 keeps the old name only for historical records, so the
index alone moves.

## Goals / Non-Goals

Goal: every current-state documentation index outside the captured record roots names its
subject under `web-ingest-gate`.

Non-Goals: rewriting DR-0001 to DR-0005, the captured history and evidence records, or the prose
of the index.

## Decisions

- Edit only the `subject:` line of `docs/history/README.md` to `web-ingest-gate:history`.

## Risks / Trade-offs

- A reader that looked up the index by its old subject would need the new value; no tracked file
  outside this Change names the old subject.

## Migration

None.
