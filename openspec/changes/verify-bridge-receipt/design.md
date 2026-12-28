# Design

## Context

See [proposal.md](proposal.md). `StageStore.promote` verifies the staged receipt with the stage
root issuer key and re-signs the promoted record (`issuer_key_id`, `signature` over canonical
JSON). `RagBridge._load_promoted` checks only `promotion_state == "promoted"` and a 64-character
digest, so a hand-crafted promoted JSON is accepted by `prepare-rag` and `deliver_from_memory`.
The bridge has no stage root; the caller supplies the public key.

## Goals / Non-Goals

**Goals:**

- Bridge preparation and in-memory delivery accept only a promoted receipt signed by the key the
  caller names.

**Non-Goals:**

- Finding a key automatically, a key registry, or schema revalidation of the receipt.
- Changing `verify-receipt`, promotion or the manifest shape.

## Decisions

1. **Pass the public key in.** `prepare(receipt, *, explicit_confirmation, public_key)` and
   `deliver_from_memory(receipt, content, *, sink, explicit_confirmation, public_key)` take an
   `Ed25519PublicKey`. `_load_promoted` calls `verify_record(record, public_key)` after its
   existing shape checks and raises `BridgeError("promoted receipt is not authentic: ...")` on
   `IntegrityError`, the same wording promotion uses for a staged receipt.
2. **CLI argument mirrors `verify-receipt`.** `prepare-rag` gains a required
   `--public-key PUBLIC_KEY_PEM` path loaded with `load_public_key`.
3. **Validation uses the stage root's public key.** `validate_authorized_workloads` loads
   `<stage>/issuer/ed25519.pub.pem` for `promoted_path`, the key the same run's issuer wrote.

## Risks / Trade-offs

- [Existing callers of `prepare-rag` without a public key file must add one] → intended; the
  public key is already exported beside the issuer key as `ed25519.pub.pem`.

## Migration

No stored receipt or manifest changes; a manifest prepared before this change remains valid
input for a reader that trusts its receipt.
