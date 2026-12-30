# Proposal

## Why

`docs/start/first-run.md` says `web-ingest` has `ingest`, `promote`, `prepare-rag` and
`validate-workloads` subcommands. The parser also has `verify-receipt`, `attest-receipt` and
`verify-attestation`, and `docs/reference/cli.md` lists all seven. The how-to duplicates the
subcommand list and is now stale.

## What Changes

- `docs/start/first-run.md` stops repeating the subcommand list and points to the CLI reference
  for the subcommands of `web-ingest`.

Not changed: the CLI, the CLI reference's command list, other start-guide statements, and
CHANGELOG (documentation-only correction).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`docs/start/first-run.md`.
