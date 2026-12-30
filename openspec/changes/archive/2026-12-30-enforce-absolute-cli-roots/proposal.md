# Proposal

## Why

`docs/reference/cli.md` declares `--stage-root`, `--bridge-root` and `--evidence` as
`ABSOLUTE_PATH`, but the parser accepts relative paths, so staging receipts, bridge manifests and
validation evidence can land in a directory relative to the caller's current directory.

## What Changes

- `build_parser` takes `--stage-root` on `ingest`, `promote` and `attest-receipt`, `--bridge-root`
  on `prepare-rag` and `--evidence` on `validate-workloads` through an absolute-path argument type
  that rejects a relative path as a usage error.
- `tests/contract/test_cli_absolute_paths.py` covers rejection of a relative path for each documented
  `ABSOLUTE_PATH` argument and acceptance of an absolute one.
- `docs/reference/cli.md` states that a relative path for these arguments is a usage error.

Not changed: `--receipt`, `--public-key`, `--out`, `--attestation` and the benchmark runner
arguments, which the documents do not declare as `ABSOLUTE_PATH`; receipt fields; the refusal
frame format.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/cli.py`, `tests/contract/test_cli_absolute_paths.py`, `docs/reference/cli.md`.
