# Proposal

## Why

`docs/decisions/README.md` tells a reader to see the Docs Registry contract at
`docs/governance/docs-registry.md`, written as a repository path, but this repository has no
`docs/governance/` directory. That file ships with the installed ETHOS product, and
`ethos status --json` lists it among the documentation sources with origin `product`. A reader
following the path in this checkout finds nothing.

## What Changes

- Reword that sentence in `docs/decisions/README.md` to say the contract is the one the installed
  ETHOS product ships as `docs/governance/docs-registry.md`, which `ethos status --json` names
  among the documentation sources.

Not changed: the decision table, any record, or any other sentence.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`docs/decisions/README.md`.
