# Proposal

## Why

The fake-clock contract tests for request deadlines replace the `time` module attribute on
`web_ingestion.transport` and `web_ingestion.policy` with a fake object. Monkeypatching a stdlib
module inside the code under test is brittle, and the earlier deadline changes recorded it as a
known limit. `IngestionController` already takes an injectable `clock`; the HTTP client and the
destination robots measurement should do the same.

## What Changes

- `SafeHttpClient` takes a keyword `clock: Callable[[], float] = time.monotonic` and uses it for
  the fetch-loop remaining-budget arithmetic.
- `policy.destination_robots` takes a keyword `clock: Callable[[], float] = time.monotonic` for
  its elapsed measurement around the destination's robots.txt fetch; `preflight` passes its own
  `self.clock`.
- The contract tests pass the fake clock into `SafeHttpClient` and the controller instead of
  patching module `time` attributes; the `_fake_time` helper is removed.

Not changed: runtime behavior under the real clock; refusal stages and reasons; receipt fields,
schemas, documents and the changelog (no behavior change).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/transport.py`, `src/web_ingestion/policy.py`, `src/web_ingestion/controller.py`,
`tests/contract/test_robots_crawl_delay.py`, `tests/contract/test_cached_destination_delay.py`.
