# Proposal

## Why

`web-ingest verify-receipt` prints `promotion_state` from the receipt document. A refusal receipt
has no `promotion_state` in its schema, so verifying one prints `promotion_state: None`, the string
form of a missing value. The command is documented to check "one staged, promoted or refusal
receipt", but its output does not name which kind it verified, and the same sentence places the
issuer key at `<stage-root>/issuer/ed25519.pub.pem` although the command reads only the key file
passed to `--public-key`.

## What Changes

- `web-ingest verify-receipt` reports `receipt_kind` as `staged`, `promoted` or `refusal`, derived
  from the receipt, instead of `promotion_state`. A signed document that is none of the three kinds
  is refused with `receipt_kind_unknown`.
- `docs/reference/cli.md` says `verify-receipt` checks the receipt against the public key file
  given by `--public-key` and reports the receipt kind.
- `CHANGELOG.md` records the output change under `[Unreleased]`.
- `tests/contract/test_cli.py` pins the reported kind for staged, promoted and refusal receipts
  and the refusal of a signed document that is no receipt kind.

Not changed: signature verification, the receipt schemas, `attest-receipt` and `prepare-rag`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/staging.py`, `src/web_ingestion/cli.py`, `docs/reference/cli.md`,
`CHANGELOG.md`, `tests/contract/test_cli.py`.
