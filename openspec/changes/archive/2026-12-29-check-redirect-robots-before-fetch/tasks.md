# Tasks

## 1. Evaluate robots before each redirect destination request

- [x] 1.1 Add `HopRobotsRefusal`, the `robot_check` keyword on `SafeHttpClient.fetch` and the
      destination robots helper in `policy.py`; update the refusal schema stages. Done when the
      schema tests pass.
- [x] 1.2 In `preflight`, replace the after-fetch `final_robots` call with the cached
      destination checker passed to `fetch`, record refusals under `hop_robots` /
      `hop_content_signal` and use the final destination's decision in the receipt. Done when
      the contract tests pass.
- [x] 1.3 Update test doubles, refusal stages in tests, `docs/reference/contracts.md` and
      `CHANGELOG.md`. Done when `check_documentation.py` passes and the full check exits 0 on
      the lane head.
