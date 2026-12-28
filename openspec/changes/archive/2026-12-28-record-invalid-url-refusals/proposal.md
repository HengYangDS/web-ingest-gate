# Proposal

## Why

The refusal contract says every admission refusal writes a signed, body-redacted refusal receipt.
A requested URL with an invalid port (`https://example.com:99999/`, `https://example.com:abc/`) or
a malformed bracketed host (`https://[::1/`) raises `ValueError` inside `canonicalize_url` before
`validate_target` returns a decision. The controller never reaches its refusal path, so the
request is refused by the CLI with no refusal receipt on disk; a malformed redirect `Location`
raises the same way inside `SafeHttpClient.fetch`.

## What Changes

- `validate_target` catches the parse `ValueError` from `canonicalize_url` and returns
  `TargetDecision(False, "", "invalid_url")`, so the controller writes a refusal receipt under
  `target` and `SafeHttpClient._admit` raises `IngestionError("invalid_url")` for a malformed
  request or redirect.
- `validate_redirect_chain` no longer canonicalizes the first URL outside `validate_target`.
- The CLI test for an invalid URL port expects the `invalid_url` reason and checks the refusal
  receipt; a new contract test file covers the request, redirect and IPv6 cases.

Not changed: the refusal-receipt schema, the `target` stage, and URLs that parse to a scheme,
hostname or address that validation refuses (`blocked_scheme`, `missing_hostname`, `blocked_ip`,
`dns_error`).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The refusal contract already states every refusal writes a receipt; `skip_specs: true`
applies.

## Impact

`src/web_ingestion/policy.py`, `src/web_ingestion/cli.py` (comment), `tests/contract/test_cli.py`,
`tests/contract/test_invalid_url_refusals.py`, `docs/reference/contracts.md`, `CHANGELOG.md`.
