# Tasks

## 1. Wait the cached destination's crawl delay before its request

- [x] 1.1 In `preflight`'s destination checker, apply `crawl_delay_allowed` to a cached
      decision against the remaining budget, sleep the allowed delay or refuse under
      `hop_robots` with `crawl_delay_exceeds_timeout`, and keep the decision cached. Done when
      the contract tests pass.
- [x] 1.2 Update the cached-destination test to expect a wait per repeated request and add a
      fake-clock test where the cached delay leaves no room. Done when the contract tests pass.
- [x] 1.3 Update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when
      `check_documentation.py` passes and the full check exits 0 on the lane head.
