# Design

## Context

`IngestionController.ingest` loops over the adapter's pages. For each page it fetches robots.txt
with `min(15.0, request.timeout_seconds)`, checks `allowed` and `content_signal_allowed`, then
fetches the page's TDM file through `page_tdm_decision` with `request.timeout_seconds` (which
caps the fetch at 15 seconds) unless the page URL is the preflight final URL. Both checks
currently receive the full timeout independently.

## Goals / Non-Goals

Goals: one `request.timeout_seconds` deadline per browser or crawl page across its robots.txt
fetch and TDM file fetch, matching the preflight sequence's rule.

Non-goals: sharing one deadline across all pages of a crawl; changing the preflight deadline; the
Firecrawl adapter call and its timeout; refusal stages, reasons, receipt fields and schemas.

## Decisions

For each page, record `page_started = self.clock()` at the start of its checks and compute the
remaining budget from `request.timeout_seconds`. The robots.txt fetch uses
`min(15.0, request.timeout_seconds)` and the TDM fetch uses the remaining budget (capped at 15
seconds by `page_tdm_decision`). A page's deadline starts after the target-decision check, so
every page has its own fresh budget and a slow earlier page does not shorten a later page's
budget. A fetch started with no time left reaches the transport's `request_timeout`, which
`SafeHttpClient` wraps as `robots_unavailable:request_timeout` or
`tdm_unavailable:request_timeout` and is recorded under `page_robots` or `page_tdm` like any
other page-check failure.

Sharing one deadline across the whole page loop was rejected: `timeout_seconds` bounds one page's
admission checks, and for crawl the adapter has already used the request's own timeout.

## Risks / Trade-offs

- A page whose robots.txt fetch consumes the whole timeout now refuses its TDM check under
  `page_tdm` with `tdm_unavailable:request_timeout` instead of fetching with a fresh timeout.
  This is the intended bound and is documented.
- Fake-clock tests patch module `time` attributes as before; no real sleeping is added.

## Migration

None. Refusal stages, reasons and receipt fields are unchanged.
