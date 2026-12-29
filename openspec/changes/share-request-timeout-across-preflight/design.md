# Design

## Context

See [proposal.md](proposal.md). `preflight` fetches robots.txt, the TDM file and the page, then
folds the final-origin TDM decision; each fetch receives its own timeout derived from
`request.timeout_seconds`, and the crawl-delay check uses the full timeout. A slow earlier fetch
does not shrink the later ones.

## Goals / Non-Goals

**Goals:**

- Bound the preflight's own fetches and crawl-delay waits by one deadline measured from the start
  of `preflight`: robots.txt, TDM file, page with its redirect chain, final-origin TDM file, and
  the waits between them.
- Refuse under `robots` with reason `crawl_delay_exceeds_timeout` when a delay no longer fits
  the remaining budget before sleeping.

**Non-Goals:**

- Bounding the page-level robots and TDM checks of browser or crawl pages after the adapter
  call; those happen after the adapter has fetched and keep their own per-check budgets.
- Changing the Firecrawl adapter timeout or the per-fetch 15-second cap for robots and TDM
  fetches.

## Decisions

1. **One deadline in `preflight`.** `started = self.clock()` at the start of the preflight's fetch
   sequence and `left()` returns `request.timeout_seconds - (self.clock() - started)`. The
   robots.txt fetch and the TDM file fetch receive `min(15.0, left())`; the final-origin TDM
   fetch receives `left()`; the page fetch receives the budget left after the TDM fetch minus
   the wait.
2. **The delay is checked before the TDM fetch and again before the sleep.** The first check
   keeps the existing refusal before any TDM request when the delay does not fit the timeout; the
   second check after the TDM fetch refuses with the same `robots` /
   `crawl_delay_exceeds_timeout` when the remaining budget shrank below the delay. Only the
   allowed delay is slept, and the page fetch receives `budget - delay` where `budget` is the
   remaining budget measured after the TDM fetch, so the wait is counted once.
3. **`clock` is injectable.** `IngestionController` takes `clock: Callable[[], float] =
time.monotonic`; tests pass a fake clock that the injected sleep advances, so the budget
   accounting is tested without real time passing.
4. **Controller size.** The pass-through `_record_refusal` wrapper is removed (callers use
   `staging.record_request_refusal`) and `_refuse` accepts `**options`, keeping the controller
   within the 500-effective-line ceiling.

## Risks / Trade-offs

- [A slow robots.txt or TDM fetch now shrinks the page fetch budget] → the request's declared
  timeout bounds the whole preflight sequence; a request whose earlier fetches consumed the
  budget refuses with the existing timeout reason of the step that runs out (`request_timeout`
  or the wrapped fetch error) instead of receiving a fresh full timeout.
- [A crawl delay that fit before a slow TDM fetch now refuses under `robots`] → the wait is
  honored only when it fits the remaining request timeout; the refusal is recorded before the
  sleep and before the page request.

## Migration

No stored receipts, declarations or schemas change. Refusal reasons and stages are the existing
ones.
