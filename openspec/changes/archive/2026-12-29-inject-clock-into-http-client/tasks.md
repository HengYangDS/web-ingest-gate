# Tasks

## 1. Inject the clock into the HTTP client and destination robots measurement

- [x] 1.1 Add a `clock` keyword to `SafeHttpClient` and use it for the fetch remaining-budget
      arithmetic; add a `clock` keyword to `policy.destination_robots` and pass `self.clock` from
      the controller. Done when the contract tests pass.
- [x] 1.2 Replace module `time` patching in `test_robots_crawl_delay.py` and
      `test_cached_destination_delay.py` with the injected clock and remove the `_fake_time`
      helper. Done when the contract tests pass and `test_robots_crawl_delay.py` stays within
      500 effective lines.
