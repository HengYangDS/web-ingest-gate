# Proposal

## Why

Promotion verifies the staged receipt's issuer signature before re-signing it. The bridge, the
next boundary, reads a promoted receipt file by `promotion_state` and a digest length only: a
hand-written JSON with `promotion_state: promoted` produces a bridge manifest and an in-memory
delivery result. The receipt's signature is never checked there, so the signed-receipt chain ends
at promotion.

## What Changes

- `RagBridge.prepare` and `RagBridge.deliver_from_memory` verify the promoted receipt against an
  `Ed25519PublicKey` supplied by the caller before accepting it; a missing, tampered or foreign
  signature is refused with `BridgeError`.
- `web-ingest prepare-rag` takes a required `--public-key PUBLIC_KEY_PEM` argument, the same
  public key file `verify-receipt` accepts.
- The runtime validation passes the stage root's issuer public key to bridge preparation.

Not changed: promotion itself, the promoted receipt schema, the bridge manifest schema and its
`sink: null` boundary, `policy_version`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The contracts reference already says promoted receipts carry a signature and describe the
bridge; `skip_specs: true` applies.

## Impact

`src/web_ingestion/bridge.py`, `cli.py`, `validation.py`, `tests/unit/test_bridge.py`,
`docs/reference/cli.md`, `docs/reference/contracts.md`, `CHANGELOG.md`.
