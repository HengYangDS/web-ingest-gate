# Design

## Context

See [proposal.md](proposal.md). `preflight` computes the requested URL's crawl delay with
`policy.crawl_delay_allowed` and sleeps it before `SafeHttpClient.fetch`; the fetch calls
`robot_check(current, remaining)` before each redirect destination and `destination_robots`
evaluates the destination's robots and `Content-Signal` within `remaining`. The destination's
`RobotsDecision.crawl_delay_seconds` is recorded in the admitted receipt but not waited.

## Goals / Non-Goals

**Goals:**

- Wait each redirect destination's declared crawl delay, when `robots.respect_crawl_delay` is
  true, before requesting that destination, and refuse when the delay leaves no room in the
  remaining request budget.
- Keep the wait within the request timeout; the wait is part of the request budget, not added
  to it.

**Non-Goals:**

- Waiting again for a destination already evaluated in the same admission (including a redirect
  back to the requested URL).
- Throttling Firecrawl page fetches in browser or crawl mode.
- Parsing fractional `Crawl-delay` values; `urllib.robotparser` accepts whole decimal seconds as
  before.

## Decisions

1. **The destination check returns its delay.** `policy.destination_robots` measures the time
   spent fetching the destination's robots.txt and calls `crawl_delay_allowed` with the budget
   left after that fetch, returning the destination's allowed delay; a delay with no room in
   that remaining budget returns stage `hop_robots` and reason `crawl_delay_exceeds_timeout`
   before any sleep. The checker receives the fetch's remaining budget, so the robots fetch and
   the wait count against the request timeout rather than extending it.
2. **`preflight` sleeps inside the checker.** After the destination decision is accepted, the
   checker calls `self.sleep(delay)` before returning, so the wait happens after the
   destination's robots and `Content-Signal` evaluation and before its request. `fetch`
   recomputes the remaining budget after the callback and raises `request_timeout` if the
   remaining budget is exhausted.
3. **A cached destination is not waited again.** The cache keyed by canonical URL is unchanged;
   once a destination has been evaluated and waited, a later redirect to the same canonical URL
   in the same admission reuses the decision and does not sleep again.

## Risks / Trade-offs

- [A destination whose declared delay exceeds the remaining budget now refuses before its
  request] → the gate cannot honor the delay within the caller's timeout; the refusal is
  recorded under `hop_robots` with reason `crawl_delay_exceeds_timeout`.
- [A redirect chain with several delaying destinations can use the whole request timeout on
  waits] → the waits count against the request timeout, like the requested URL's wait.
- [A redirect loop back to an already delayed destination does not wait again] → the decision
  is cached per admission, matching the single robots evaluation.

## Migration

No stored receipts or declarations change shape. New refusals use the existing `hop_robots`
stage with a reason already used by the requested URL's wait (`crawl_delay_exceeds_timeout`).
