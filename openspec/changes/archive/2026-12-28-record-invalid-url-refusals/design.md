# Design

## Context

See [proposal.md](proposal.md). `validate_target` starts with `canonicalize_url(url)`, which calls
`urlsplit(url)` (raises `ValueError("Invalid IPv6 URL")` for an unclosed bracket) and reads
`parts.port` (raises `ValueError` for a non-numeric or out-of-range port). Callers
`IngestionController._validate_target` and `SafeHttpClient._admit` expect a `TargetDecision` or an
`IngestionError`, not a `ValueError`, so the controller's `except IngestionError` refusal path is
skipped and no refusal receipt is written.

## Goals / Non-Goals

**Goals:**

- A URL that cannot be parsed is an ordinary target refusal with a refusal receipt, both for a
  request and for a redirect hop.

**Non-Goals:**

- URL repair or normalization of malformed input.
- Changing the existing reasons for URLs that parse.

## Decisions

1. **One catch in `validate_target`.** Wrap `canonicalize_url(url)` in `try` / `except
ValueError` and return `TargetDecision(False, "", "invalid_url")`. The reason is a fixed
   string, so no port text or host from the malformed URL enters the receipt; the controller
   records it under `target` without `requested_url` because the target was not validated.
2. **Redirect hops take the same path.** `SafeHttpClient.fetch` catches a `ValueError` from
   `urljoin(current, location)` as `IngestionError("invalid_url")`, and `_admit` raises
   `IngestionError(decision.reason)` for a non-allowed decision, so a malformed `Location` becomes
   an `IngestionError("invalid_url")` and the existing `transport`, `robots` or `tdm` refusal path
   records it. `fetch_robots` and `fetch_tdm` wrap a `ValueError` from their own `urlsplit` as
   `robots_unavailable:invalid_url` and `tdm_unavailable:invalid_url`.
3. **Drop the pre-loop `canonicalize_url` in `validate_redirect_chain`.** The loop calls
   `validate_target` for every element, so the separate first-element call only added a raise
   path for malformed input.

## Risks / Trade-offs

- [A malformed URL no longer raises a raw `ValueError` to library callers] → those callers already
  treat a non-allowed `TargetDecision` as refusal; the CLI still exits 1 with `invalid_url`.

## Migration

No stored state changes; receipts written before this change are unaffected.
