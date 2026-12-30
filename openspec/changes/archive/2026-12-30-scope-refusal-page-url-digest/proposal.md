# Proposal

## Why

`docs/reference/contracts.md` says a refusal receipt "always carries the SHA-256 of the requested
URL and of the page URL". A preflight refusal receipt (target, allowlist, robots, content signal,
tdm, transport, content type, extraction, page budget, handler, page) carries only
`requested_url_sha256`; `page_url_sha256` is written only by a refusal that names a page URL, a
page-level or redirect-hop refusal. The 2026-12-26 design recorded the intent as "the SHA-256 of
the requested URL and, for a page refusal, of the page URL".

## What Changes

- `docs/reference/contracts.md` states that a refusal receipt always carries the SHA-256 of the
  requested URL, and also the SHA-256 of the page URL when the refusal names a page URL; a URL
  itself is carried only when that target passed public-target validation.
- `tests/contract/test_refusal_receipts.py` pins the closed field set of a preflight refusal
  receipt (no page URL or page URL digest) beside the existing page-level refusal assertions.

Not changed: the refusal code, the refusal-receipt schema, and CHANGELOG (documentation
correction with a test lock).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`docs/reference/contracts.md`, `tests/contract/test_refusal_receipts.py`.
