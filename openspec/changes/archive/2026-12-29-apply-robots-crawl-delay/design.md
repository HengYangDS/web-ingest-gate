# Design

## Context

See [proposal.md](proposal.md). `preflight` evaluates robots.txt for `request.url`, then
fetches the TDM reservation file and the page with no pause. `RobotsDecision.crawl_delay_seconds`
holds the `Crawl-delay` value parsed by `urllib.robotparser` for the gate's user agent, and the
staged receipt records it. `ingestion-policy.json` sets `robots.respect_crawl_delay: true`, but
no code reads that field.

## Goals / Non-Goals

**Goals:**

- Honor the declared crawl delay in the gate's own request sequence and refuse, rather than
  sleep past the caller's budget, when the declared delay exceeds the request timeout.
- Make the wait testable without real sleeping.

**Non-Goals:**

- Throttling the Firecrawl adapter's page fetches in browser or crawl mode; the adapter is a
  separate process and the gate has no hook into its per-page requests.
- Waiting between the robots.txt fetch and the TDM file fetch, or before a final-origin TDM
  fetch after a redirect; the delay guards the page request.
- Parsing fractional `Crawl-delay` values; the parser accepts whole decimal seconds as before.

## Decisions

1. **A declaration reader.** `declarations.respect_crawl_delay()` returns the boolean
   `robots.respect_crawl_delay` and raises `DeclarationError` when it is not a boolean. The
   `ingestion-policy` schema gains the field under `robots` and requires it.
2. **The wait sits in `preflight` before the page fetch.** After the robots and content-signal
   checks, when `respect_crawl_delay()` is true and `robots.crawl_delay_seconds > 0`, the delay
   decision and an over-budget refusal come before the TDM file fetch, while the sleep itself
   comes after it, just before the page request:
   - if the delay does not leave room within `request.timeout_seconds` (delay greater than or
     equal to the timeout), `preflight` refuses under `robots` with reason
     `crawl_delay_exceeds_timeout` before the TDM file fetch (no TDM or page request is made);
   - otherwise it calls `self.sleep(delay)` before `self.http_client.fetch(...)`, and the page
     fetch receives the remaining `timeout_seconds - delay` as its timeout.
     `IngestionController` takes a keyword `sleep: Callable[[float], None] = time.sleep` so tests
     record the call and the suite never sleeps.
3. **The existing refusal stages carry the refusal.** `crawl_delay_exceeds_timeout` uses the
   `robots` stage, matching the robots decision that declared the delay; no schema or stage
   change is needed.

## Risks / Trade-offs

- [A site with a large `Crawl-delay` now refuses under `robots` when the delay exceeds the
  request timeout] → the gate cannot honor the delay within the caller's budget; refusing keeps
  the declared policy instead of silently ignoring it.
- [Browser and crawl pages are fetched by Firecrawl after the wait] → the gate only delays its
  own page request; adapter-side throttling stays out of scope and is recorded as a limit.
- [The request timeout bounds the page fetch, not the whole admission] → robots, TDM and
  final-origin checks keep their own budgets; this pre-existing limit is unchanged.

## Migration

No stored receipts or declarations change shape beyond the required `respect_crawl_delay` field
that `ingestion-policy.json` already carries; `policy_version` is unchanged because the
declaration document is unchanged.
