# Tasks

## 1. Apply the destination's declared crawl delay before its request

- [x] 1.1 Extend `policy.destination_robots` to return the allowed crawl delay from
      `crawl_delay_allowed` and a `hop_robots` / `crawl_delay_exceeds_timeout` refusal when the
      delay leaves no room in the remaining budget. Done when the policy tests pass.
- [x] 1.2 In `preflight`, sleep the destination's allowed delay inside the destination checker
      after the decision is accepted and before the request. Done when the contract tests pass.
- [x] 1.3 Add regression tests for the destination wait within the remaining budget, the
      no-room refusal, the `respect_crawl_delay: false` case and the cached-destination reuse;
      update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when the full check exits 0
      on the lane head.
