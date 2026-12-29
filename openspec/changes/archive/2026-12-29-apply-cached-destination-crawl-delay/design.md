# Design

## Context

See [proposal.md](proposal.md). `preflight` seeds `robots_cache` with the requested URL's
robots decision and its destination checker returns immediately when the canonical URL is
already cached. The crawl delay is waited only when a new destination is evaluated in
`policy.destination_robots`; a redirect back to a cached destination (the requested URL or an
earlier hop) is requested without a wait.

## Goals / Non-Goals

**Goals:**

- Wait the declared crawl delay before every request to a redirect destination, including a
  destination whose robots decision is cached, within the remaining request budget.
- Refuse under `hop_robots` with reason `crawl_delay_exceeds_timeout`, with the destination as
  `page_url`, before sleeping when the cached delay leaves no room.

**Non-Goals:**

- Re-fetching robots.txt or re-evaluating `Content-Signal` for a cached destination.
- Throttling Firecrawl page fetches; the non-Go to in the previous changes applies.

## Decisions

1. **Cache the decision, wait for every request.** `robots_cache` keeps only the robots
   decision. On a cache hit the checker calls `crawl_delay_allowed(cached, remaining)` with the
   remaining request budget the fetch passes in (no robots fetch happens on this path, so the
   value is current), refuses under `hop_robots` when the delay leaves no room, otherwise sleeps
   the allowed delay and returns. A new destination still goes through
   `policy.destination_robots` as before.
2. **A cached refusal uses the hop stage.** The refusal writes a receipt under `hop_robots`
   with reason `crawl_delay_exceeds_timeout` and the destination as `page_url`, through the same
   refusal path as a new destination's delay refusal, then raises `contracts.HopRobotsRefusal`
   so the destination is not requested.

## Risks / Trade-offs

- [A redirect loop back to a delayed destination now sleeps before each repeated request] →
  each wait counts against the remaining request budget; once a repeated wait no longer fits,
  the cached-delay check refuses under `hop_robots` with reason `crawl_delay_exceeds_timeout`,
  and the transport's post-callback `request_timeout` applies only when the remaining budget is
  already exhausted.
- [A cached destination with a delay larger than the remaining budget now refuses where it
  previously proceeded] → the delay is honored; a request the gate cannot honor within the
  caller's timeout is refused before it is sent.

## Migration

No stored receipts, declarations or schemas change. Refusals use the existing `hop_robots`
stage and `crawl_delay_exceeds_timeout` reason.
