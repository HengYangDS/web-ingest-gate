# Tasks

## 1. Add cached-destination crawl-delay boundary tests

- [x] 1.1 Add a fake-clock redirect-loop test where the cached destination's delay equals the
      remaining request budget and the gate refuses under `hop_robots` with
      `crawl_delay_exceeds_timeout` and the cached destination as `page_url`. Done when the
      contract tests pass.
- [x] 1.2 Add a redirect-loop test with `respect_crawl_delay` false that asserts no sleep on the
      cached destination. Done when the contract tests pass.
