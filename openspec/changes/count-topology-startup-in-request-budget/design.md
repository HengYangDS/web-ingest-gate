# Design

## Context

`stage_with_firecrawl` obtains `remaining = admitted[4]` from the preflight, refuses when it is
already zero, then enters `firecrawl_runtime()`, which starts Compose with a startup timeout of
180 seconds, and constructs `FirecrawlClient(endpoint, timeout_seconds=remaining)`. The
contracts reference currently says topology startup is not counted against the budget.

## Goals / Non-Goals

Goals: count topology startup time against the request's remaining budget and refuse under
`handler`/`request_timeout` when startup consumes it.

Non-Goals: changing the preflight deadline, the topology startup or teardown timeouts, the
adapter's timeout semantics, or page-level deadlines.

## Decisions

- Add `clock: Callable[[], float] = time.monotonic` to `stage_with_firecrawl`. Read
  `started = clock()` after the pre-start zero check and immediately before entering
  `firecrawl_runtime`; after the context yields the endpoint, compute
  `remaining = admitted[4] - (clock() - started)` and pass that to `FirecrawlClient`.
- When the post-start `remaining <= 0`, record the same `handler`/`request_timeout` refusal
  receipt and raise `IngestionError("request_timeout")`; the `firecrawl_runtime` context exits
  normally, so its teardown removes the topology.
- Call `IngestionController(clock=clock).preflight` when `admitted` is absent, so one injected
  clock covers both preflight and startup in tests and callers.

## Risks / Trade-offs

- The elapsed time is measured from just before entering the topology context, not from the
  start of the request; the preflight's own deadline already bounded the earlier part and the
  gap is microseconds under the real clock.
- A topology whose startup alone exceeds the budget is still started and then torn down; the
  time is bounded by the existing startup timeout, not by the request timeout.

## Migration

None. The default clock preserves real-time behavior except that startup now reduces the budget.
