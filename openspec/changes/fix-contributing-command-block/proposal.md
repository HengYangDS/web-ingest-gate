# Proposal

## Why

`CONTRIBUTING.md` lists `ethos report` among the ETHOS commands for local repository changes. The
installed ETHOS 0.3.0-beta.3 has no `report` command: `ethos report` answers `Unknown command
"report"`, and `ethos --help` lists adopt, attestation, host, land, mcp, plan, prove, publish and
status. The other commands and flags named in the canonical docs exist.

## What Changes

- Remove the `ethos report` line from the command block in `CONTRIBUTING.md`. The block already
  starts with `ethos status`, which reports where the repository stands.

Not changed: any other command, flag or sentence in the canonical docs.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`CONTRIBUTING.md`.
