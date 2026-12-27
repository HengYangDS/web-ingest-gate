# Design

## Context

The v3 framework-benchmark record shows two `firecrawl` crawl timeouts at the 45 s client deadline
and names a re-check of bounded crawl timing as its next gate. On 2026-12-27 a probe ran through
one disposable loopback Firecrawl topology with a 180 s client deadline: direct HTTP fetches of the
same ten quotes pages before, inside and after the Firecrawl runs; single-page scrapes;
two sequential ten-page crawls; and `docker stats --no-stream` samples every 2.5 s during each
crawl.

## Goals / Non-Goals

Goals: keep the probe result as a body-redacted evidence record beside the v3 benchmark record,
with measurements and limits stated.
Non-goals: no code, runner, deadline, policy or schema change, and no edit to the v3 record.

## Decisions

- Keep the probe as its own record instead of editing the v3 benchmark record: each run stays
  its own record, and the v3 record already records the timeout.
- Store only timings, counts and percentages; no page bodies.
- State the finding as the combination of steady high network latency and Firecrawl per-page
  overhead with run-to-run variance, and list what was not measured under limits.

### Alternatives

- Re-running the probe with a fixed container-name sample and an old-image comparison was
  rejected: that needs another disposable topology run and the current measurements already
  separate network baseline from Firecrawl service time at this level.

## Risks / Trade-offs

- One probe window and two crawl rounds; the numbers are point observations.
- The container CPU sample collapsed the container name suffix; the limits note it.

## Migration Plan

No migration; the file is additive.
