# Design

## Context

`FirecrawlClient.crawl` computes `deadline = time.monotonic() + self.timeout_seconds`, derives
each request timeout from `time.monotonic()`, and sleeps between polls with
`time.sleep(min(poll_interval_seconds, remaining))`. The timeout test uses
`timeout_seconds=0.2` and a 0.02 s poll interval against a live loopback fixture server that
never completes, so the test waits on real time.

## Goals / Non-Goals

Goals: inject the clock and sleep function into `FirecrawlClient` and make the timeout test
deterministic.

Non-Goals: changing the adapter's real-clock behavior or timeout defaults; injecting time into
`scrape` or `urlopen`; receipts or documents.

## Decisions

- `FirecrawlClient.__init__` takes keyword `timeout_seconds=45.0`, `clock=time.monotonic`
  and `sleep=time.sleep`, and stores `self.clock` and `self.sleep`; `crawl` replaces every
  `time.monotonic()` with `self.clock()` and the poll sleep with `self.sleep()`.
- The timeout test passes a fake clock and a sleep that advances it by the requested seconds;
  the crawl loop reaches its deadline without wall-clock waiting.

## Risks / Trade-offs

- The default `time.monotonic`/`time.sleep` are bound at import time, so globally patching the
  `time` module no longer affects the adapter; no test or caller relies on that.
- `scrape` still passes `self.timeout_seconds` directly to `urlopen`; only the crawl deadline
  and poll loop use the injected functions.
- An injected `sleep` must advance the injected `clock`; a fixed clock with a non-advancing
  sleep keeps the poll loop running until the server or a socket fails.

## Migration

None. Defaults preserve existing behavior.
