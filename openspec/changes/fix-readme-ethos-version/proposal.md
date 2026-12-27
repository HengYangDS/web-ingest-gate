# Proposal

## Why

The `Status` section of `README.md` named a specific ETHOS release (`0.2.0`). After
`rebind-ethos-0-3-0-beta-2` moved the pin, the line was stale, and any release name copied into
the README goes stale again on the next rebind. The owner directed on 2026-12-27 that the README
state no specific ETHOS version.

## What Changes

- Remove the specific ETHOS version from the `Status` sentence in `README.md` and name
  `.config/mise/config.toml` as the file that declares the release.

No behavior, policy, schema or other documentation changes. The ETHOS pin stays as declared.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None (`skip_specs: true`).

## Impact

- One sentence of `README.md`.
