# Design

## Context

`SafeHttpClient.fetch` measures elapsed time with `time.monotonic()` and
`policy.destination_robots` measures the robots.txt fetch with `time.monotonic()`. The
fake-clock tests replace the `time` attribute on both modules with a fake object so the elapsed
budget follows a test clock. `IngestionController` already accepts `clock` and the previous
preflight-deadline change recorded the module patching as a known limit.

## Goals / Non-Goals

Goals: replace module `time` patching in the deadline tests with injectable clocks on
`SafeHttpClient` and `destination_robots`, matching the controller's pattern.

Non-goals: any behavior change under the real clock; changing when deadlines start or how
budgets are divided; the Firecrawl adapter timeout; receipt or document changes.

## Decisions

- `SafeHttpClient.__init__` gains `clock: Callable[[], float] = time.monotonic`; its `fetch`
  loop calls `self.clock()` instead of `time.monotonic()`.
- `policy.destination_robots` takes a keyword `clock: Callable[[], float] = time.monotonic`
  for its start and remaining measurement. `preflight`'s `check_destination` passes
  `clock=self.clock`, so the controller's clock drives both the destination fetch budget and its
  measurement. A `SafeHttpClient` created by `IngestionController` when none is supplied receives
  the controller's clock.
- Tests construct `SafeHttpClient(..., clock=lambda: clock.now)` and keep the controller clock as
  before; `mock.patch.object(... "time", ...)` and the `_fake_time` helper are removed.

## Risks / Trade-offs

- A caller that passes a fake clock to `IngestionController` but not to its `SafeHttpClient`
  would see different clocks in the two measurements; production uses the same default
  `time.monotonic` for both and tests pass the same fake clock.
- Removing module patches shortens `test_robots_crawl_delay.py`, which was at the 500-line
  ceiling.

## Migration

None. Defaults preserve existing behavior.
