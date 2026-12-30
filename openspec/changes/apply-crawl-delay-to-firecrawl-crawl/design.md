# Design

## Context

`FirecrawlClient.crawl` posts `/v1/crawl` with `limit`, `maxConcurrency: 1`,
`maxDiscoveryDepth: 1`, `allowBackwardLinks: false`, `ignoreSitemap: true` and `scrapeOptions`.
The Firecrawl crawl API accepts a top-level `delay` in seconds between scrapes, which forces
concurrency 1. `stage_with_firecrawl` builds the `browser_handler` from the admitted tuple,
whose second field is the admitted `RobotsDecision` (the final destination's decision recorded
on the receipt).

## Goals / Non-Goals

Goals: pace the pages fetched by a Firecrawl crawl job with the admitted robots decision's
declared crawl delay when the declaration respects crawl delay.

Non-Goals: changing the preflight wait, adding a new refusal path for a delay that no longer
fits the remaining budget, throttling browser `scrape` (one page), per-host delays for
discovered URLs, or robots/TDM reevaluation of crawl pages.

## Decisions

- `FirecrawlClient.crawl` takes `delay: float | None = None` and sets `"delay": delay` in the
  crawl payload only when `delay is not None`, so the payload is unchanged for callers that do
  not pass it.
- `stage_with_firecrawl` reads `delay, _reason = crawl_delay_allowed(admitted[1], remaining)`
  only for `request.mode == "crawl"` and passes `delay=delay or None` to `client.crawl`. The
  helper already returns `0.0` when `robots.respect_crawl_delay` is false, when the decision has
  no positive delay or when its decision is not a positive number; `or None` omits the payload
  field in those cases.
- The delay is not re-checked against the post-startup budget, so the crawl job simply runs
  under the adapter's remaining timeout; a first page may still complete within budget.

## Risks / Trade-offs

- The delay comes from the admitted robots decision (the final redirect destination's decision
  when the requested URL redirected); a cross-origin redirect therefore paces the crawl with the
  final destination's declared delay, matching the receipt.
- A crawl delay larger than the remaining budget can no longer complete more than one scrape
  before the adapter timeout; the request then refuses through the existing handler timeout
  path, not a new crawl-delay refusal.
- Firecrawl applies one `delay` to every scrape in the job; a page on another origin is not
  given its own robots crawl delay.

## Migration

None. Callers that omit `delay` send the same crawl payload as before.
