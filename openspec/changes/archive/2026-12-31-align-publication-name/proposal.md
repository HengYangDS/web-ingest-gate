# Proposal

## Why

The rename Change `rename-to-web-ingest-gate` (2026-12-26, DR-0006) set the current identity to
Web Ingest Gate (`web-ingest-gate`) and moved current-state documentation prose to the new name.
`docs/reference/publication.md` is a current canonical reference page whose subject is
`web-ingest-gate:publication-boundary`, but its first sentence still calls the repository a
"publication of Controlled Web Ingestion", the identity DR-0004 recorded and DR-0006 superseded.

## What Changes

- `docs/reference/publication.md` names the repository Web Ingest Gate in its opening sentence.

Not changed: DR-0004, the decisions index row that titles it, the `CHANGELOG.md` entry recording
the rename, the historical records that name Controlled Web Ingestion, the
`controlled-web-ingestion` paths those records link, and the neutral `web-ingestion` identifiers
(schema ids, Compose project name, import package).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`docs/reference/publication.md`.
