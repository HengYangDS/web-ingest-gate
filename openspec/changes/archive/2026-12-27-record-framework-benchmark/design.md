# Design

## Context

`tools/benchmark/run_framework_comparison.py` runs one candidate and case at a time and writes a
body-redacted record. The July v2 record was produced against an already-running Firecrawl endpoint,
older dependencies and an older Firecrawl image release. The owner asked for a rerun on the
current tree.

## Goals / Non-Goals

Goals: keep a current body-redacted record of the five candidates across the three cases on the
current dependency and image pins, including per-case status, counts, timing, memory, error text
and the JavaScript marker, and state how the results relate to the v2 decisions.
Non-goals: no code, policy, schema or runner change; no new candidate or case; not a throughput
benchmark.

## Decisions

- Run each case with the tracked runner's functions on commit `41ee302`; a local untracked driver
  only adds an in-memory check for the JavaScript marker string, because the runner discards page
  bodies after hashing.
- Run browser and Firecrawl cases under one ETHOS host ticket each; the light cases (Scrapy and
  Jina Reader) ran directly.
- Keep the first attempt of every case in `records`; the declared-repeat retry of the failed
  `firecrawl` crawl case is recorded separately in `retry_runs`.
- Keep the v2 record unchanged as history.

### Alternatives

- Editing or replacing the v2 record was rejected: each run stays its own dated record.
- Raising the 45 s Firecrawl client deadline was rejected: that would change the measured
  contract instead of recording it.

## Risks / Trade-offs

- The workload depends on live public fixtures (`example.com`, `quotes.toscrape.com`) and on the
  external `r.jina.ai` endpoint; site or endpoint changes show up as digest or status changes.
- Firecrawl elapsed values here include starting and removing a disposable Compose topology per
  case, so they are not comparable with the v2 values recorded against an already-running service.
- One run per case is a point observation, not a distribution.

## Migration Plan

No migration; the file is additive.
