# Design

## Context

See [proposal.md](proposal.md). `IngestionController._stage_page` builds the receipt from the
extracted content and hashes it into `content_sha256`. For the static route the controller holds
the raw `HttpFetch.body` bytes before extraction; for browser and crawl routes the Firecrawl
adapter returns extracted markdown pages and no raw bytes.

## Goals / Non-Goals

**Goals:**

- Record the SHA-256 of the raw response bytes beside the extracted-content digest where the gate
  fetched those bytes itself.
- Keep the receipt schemas closed and the browser and crawl receipt shape unchanged.

**Non-Goals:**

- Persisting response bytes or changing `content_sha256`.
- A raw-bytes digest for browser and crawl pages; the adapter contract returns no raw bytes.

## Decisions

1. **One optional schema field, recorded only where the bytes exist.** `raw_body_sha256` is an
   optional string property (64 lowercase hex characters) on the stage and promotion receipt
   schemas. `_stage_page` takes `raw_body_sha256: str | None = None` and includes the field only
   when given; the static route passes `sha256(target.body).hexdigest()`.
2. **No policy declaration changes.** The digest is provenance, not an admission decision, so
   `policy_version` does not change and existing receipts stay promotable under the same policy.
3. **The runtime-validation evidence summary keeps its current field list.**
   `validation.RECEIPT_FIELDS` does not gain `raw_body_sha256`: browser and crawl receipts lack
   it, and the evidence summary stays comparable across routes; the full receipt still carries it.
4. **Browser and crawl receipts omit the field although preflight held raw bytes.** The preflight
   response is not the source of the Firecrawl page text, so hashing it into the page receipt
   would name the wrong bytes.

## Risks / Trade-offs

- [A browser or crawl receipt has no raw digest] → stated as the adapter boundary; the committee
  gap closes only for the route whose bytes the gate fetches.

## Migration

No stored receipt is rewritten. `promote` re-signs whatever valid staged receipt it admits and
keeps the optional field when present.
