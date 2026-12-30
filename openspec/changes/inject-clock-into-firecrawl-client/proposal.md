# Proposal

## Why

`FirecrawlClient.crawl` reads `time.monotonic()` and sleeps with `time.sleep()` directly, so its
timeout test waits on the real clock and the adapter still uses module time after the HTTP
client and controller took injectable clocks. The clock-injection change recorded this as a
known limit.

## What Changes

- `FirecrawlClient` takes keyword `clock: Callable[[], float] = time.monotonic` and
  `sleep: Callable[[float], None] = time.sleep`; `crawl` uses them for its deadline, remaining
  request timeouts and poll sleep.
- `tests/unit/test_firecrawl_client.py` gives the crawl timeout test a fake clock and sleep that
  advances it, so the test does not depend on real elapsed time.

Not changed: the adapter protocol, endpoints, crawl payload, timeout defaults, `scrape` request
timeout, receipt fields and documents (no behavior change under the real clock).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/adapters/firecrawl.py`, `tests/unit/test_firecrawl_client.py`.
