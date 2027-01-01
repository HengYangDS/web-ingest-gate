# Proposal

## Why

After `wrap-reference-prose` (2027-01-01) the canonical documentation still holds a few lines
longer than the 100-column convention: the fenced `prepare-rag` usage command in
`docs/reference/cli.md` (115 columns), the text flow diagram in `docs/guides/first-run.md` (113
columns), the superseded banner and replacement notes in DR-0001 to DR-0004, and one paragraph
line in DR-0010 (101 columns). Prettier runs with preserved prose wrapping and leaves fenced
blocks as authored, so nothing rewraps them.

## What Changes

- Wrap the fenced `prepare-rag` usage command in `docs/reference/cli.md` with a backslash
  continuation, like the `ingest` command above it.
- Wrap the flow diagram in `docs/guides/first-run.md` at an arrow into two lines.
- Rewrap the over-100-column prose lines in DR-0001, DR-0002, DR-0003, DR-0004 and DR-0010 at
  100 columns; the superseded banner blockquotes continue with `> `.

Not changed: any wording, any decision's content or status, tables (formatted by Prettier), and
captured records.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`docs/reference/cli.md`, `docs/guides/first-run.md`, `docs/decisions/dr-0001-ethos-adopter-boundary.md`,
`docs/decisions/dr-0002-delivery-train-boundary.md`, `docs/decisions/dr-0003-dual-hosted-delivery.md`,
`docs/decisions/dr-0004-controlled-web-ingestion-position.md`,
`docs/decisions/dr-0010-tdm-reservation-policy-input.md`.
