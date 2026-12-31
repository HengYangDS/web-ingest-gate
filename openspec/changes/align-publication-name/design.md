# Design

## Context

DR-0006 (2026-12-26) renamed the repository from Controlled Web Ingestion to Web Ingest Gate and
stated that current-state prose uses the new name. The rename Change edited the current-state
documentation but missed the opening sentence of `docs/reference/publication.md`, which wraps the
old name across two lines and therefore escaped a single-line search. The remaining occurrences
of the old name are historical, among them the superseded DR-0004 and earlier decision records,
their rows in `docs/decisions/README.md`, the `CHANGELOG.md` entry recording the rename, and
captured evidence records.

## Goals / Non-Goals

Goal: the current canonical reference page names the repository by its current identity.

Non-Goals: rewriting DR-0004, the decisions index row, the changelog, captured records, or the
paths those records link; renaming the neutral `web-ingestion` identifiers.

## Decisions

- Change the opening sentence to "a portable, body-redacted publication of Web Ingest Gate" and
  leave the rest of the page as written; the sentence is the only current-state occurrence of the
  old name in a canonical document.

## Risks / Trade-offs

- None material: the page's subject and links do not change, and no other document quotes this
  sentence.

## Migration

None.
