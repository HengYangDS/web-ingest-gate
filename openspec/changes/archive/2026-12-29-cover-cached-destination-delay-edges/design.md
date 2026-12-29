# Design

## Context

`preflight`'s destination checker refuses a cached destination whose crawl delay leaves no room
in the remaining request budget through the shared `crawl_delay_allowed` helper. The existing
suite covers the helper and the slows-by-exhaustion cached path (delay 4 leaves room after one
loop but not after the next), but not the exact `delay == remaining` boundary or
`respect_crawl_delay: false` on a cache hit.

## Goals / Non-Goals

Goals: directly exercise the controller's cached-destination branch for the equality boundary and
for a false crawl-delay declaration.

Non-goals: any runtime change; changing the shared helper; touching files at the 500-line
ceiling (`test_robots_crawl_delay.py`).

## Decisions

Place both tests in a new `tests/contract/test_cached_destination_delay.py`; the existing
crawl-delay and final-origin test files are at or near the 500 effective-line ceiling. Use a
redirect loop whose second request returns to the cached requested URL. For the boundary test,
inject the controller `clock` and patch the module `time` used by `transport` and `policy` with
the same fake clock; the controller's `sleep` advances it.
The robots delay is 4 s, the request timeout 30 s; the two transports advance the clock and the
second 4.0 s sleep adds to the elapsed time, so the cached hop sees remaining 4.0 s and refuses.
Both tests assert that `robots.txt` was fetched twice (preflight and the new `/loop` destination),
pinning the cached revisit as a cache hit, and both use the fake clock. For the false-declaration
test, patch `declarations.respect_crawl_delay` to false and assert no sleeps while the loop runs
to `redirect_limit_exceeded`.

## Risks / Trade-offs

- The tests depend on fake-clock arithmetic mirroring the existing crawl-delay tests; a future
  change to where the deadline starts would need these timings updated alongside the existing
  fake-clock tests.
- The new test file stays below the 500 effective-line ceiling.

## Migration

None.
