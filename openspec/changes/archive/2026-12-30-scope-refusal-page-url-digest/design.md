# Design

## Context

`staging.record_request_refusal` adds `page_url_sha256` only when `page_url` is given, and
`page_url` only when the page target passed public-target validation. `controller._refuse` for
preflight refusals passes no page URL; page-level and redirect-hop refusals pass the page URL.
`contracts.md` currently reads "A refusal receipt always carries the SHA-256 of the requested URL
and of the page URL; it carries the URL itself only when that target passed public-target
validation". The first clause overstates what a preflight refusal receipt holds.

## Goals / Non-Goals

Goals: make the contracts sentence match the code and the original design intent, and pin the
preflight refusal receipt's field set with a test.

Non-Goals: adding `page_url_sha256` to preflight refusal receipts, changing the schema, or
changing any refusal reason.

## Decisions

- Reword the sentence to name both cases positively: a refusal receipt always carries
  `requested_url_sha256` and `requested_url` only when the requested target passed
  public-target validation; a page-level or redirect-hop refusal also carries
  `page_url_sha256` and `page_url` only when that page target passed the same validation.
- The `robots` preflight refusal test in `tests/contract/test_refusal_receipts.py` now asserts
  the exact key set of its receipt, so a field added or removed there fails the closed set, and
  the page-level `page_robots` refusal test now asserts `page_url_sha256` beside `page_url`.

## Risks / Trade-offs

- The closed key set includes the signature fields and `decided_at`, which are fixed per receipt;
  adding any field to preflight refusal receipts will require updating the test.

## Migration

None.
