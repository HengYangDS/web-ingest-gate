# Proposal

## Why

`docs/history/README.md` is a current-state index under document control, yet its front-matter
subject is `controlled-web-ingestion:history`. The rename Change `rename-to-web-ingest-gate`
moved the current documentation subjects to `web-ingest-gate:*` (decision 3 of its design) and
touched every other current index; this one kept the old prefix. The rename Change left the
decision records written before it (DR-0001 to DR-0005) and the captured records under their
old subjects; this index is neither a decision record nor a captured record.

## What Changes

- Change the subject of `docs/history/README.md` to `web-ingest-gate:history`.

Not changed: its prose or links, any decision record, or any captured record under
`docs/evidence/` and `docs/history/`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`docs/history/README.md`.
