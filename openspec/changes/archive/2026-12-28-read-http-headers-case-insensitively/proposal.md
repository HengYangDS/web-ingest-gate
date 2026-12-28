# Proposal

## Why

HTTP header names are case-insensitive, but the runtime reads response headers with exact-case
dictionary lookups: `Location` for redirects, `Content-Type` for the media-type check, the text
of a static receipt and the TDM HTML meta check. A server that sends `location:` or `content-type:`
in lower case is refused as `redirect_without_location` or `content_type_not_allowed`, or has its
TDM meta ignored.

## What Changes

- One `header_value(headers, name)` helper in `contracts.py` returns the first header value whose
  name matches case-insensitively.
- `transport.fetch` uses it for `Location`; `controller.preflight` and the static route use it for
  `Content-Type`; `tdm.final_tdm_decision` uses it for `Content-Type`; `tdm._tdm_header_value`
  delegates to it. Stored headers and receipts keep their current shape.

Not changed: header values, the refusal schema, policy declarations (`policy_version` stays the
same) and the TDM reservation header precedence.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The contract already says the gate follows redirects and reads the media type;
`skip_specs: true` applies.

## Impact

`src/web_ingestion/contracts.py`, `transport.py`, `controller.py`, `tdm.py`,
`tests/contract/test_header_case.py`, `docs/reference/contracts.md`, `CHANGELOG.md`.
