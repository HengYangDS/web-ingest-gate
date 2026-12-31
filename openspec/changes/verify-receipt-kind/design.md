# Design

## Context

The three tracked receipt schemas are closed: `stage-receipt` and `promotion-receipt` carry
`promotion_state` with the constant `staged` or `promoted`, and `refusal-receipt` carries no
`promotion_state` but a `refusal_id`. `cli.py` reports `("promotion_state",
str(document.get("promotion_state")))` after `verify_record`, so a verified refusal receipt prints
`promotion_state: None` and a signed document that is no receipt prints the same. The prose in
`docs/reference/cli.md` names `<stage-root>/issuer/ed25519.pub.pem` while the usage line takes
`--public-key PUBLIC_KEY_PEM`.

## Goals / Non-Goals

Goals: one reported field that names the verified receipt kind for every kind the command accepts,
and documentation that matches the command's arguments.

Non-Goals: changing signature verification, validating the full receipt schema in
`verify-receipt`, or changing `attest-receipt` or `prepare-rag`.

## Decisions

- `staging.receipt_kind(document)` is the single owner of the kind: `refusal` when the document has
  `refusal_id`, otherwise `promotion_state` when it is `staged` or `promoted`; any other document
  raises `IntegrityError("receipt_kind_unknown")` after its signature verifies.
- `verify-receipt` reports the fields `receipt`, `verified` and `receipt_kind` in place of
  `promotion_state`; the output shape is the same for all three kinds.
- `docs/reference/cli.md` says the command checks the receipt against the public key file given by
  `--public-key`, names the stage root's key as the usual file, and names the three kind values.

## Risks / Trade-offs

- Replacing `promotion_state` with `receipt_kind` changes the JSON field name of `verify-receipt`;
  the project is at 0.1.0 and the field was undocumented, and the CHANGELOG records the change.
- A signed document outside the three receipt kinds, which `verify-receipt` previously accepted
  with `promotion_state: None`, is now refused.

## Migration

None.
