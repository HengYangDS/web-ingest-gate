# Tasks

## 1. Check the final origin's robots after a cross-origin redirect

- [x] 1.1 In `preflight`, when the final URL's origin differs from the requested origin, fetch
      and evaluate the final origin's robots and refuse under `final_robots` or
      `final_content_signal`; record the final robots decision in the receipt; add the two
      refusal stages to the schema. Done when the contract tests pass.
- [x] 1.2 Update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when
      `check_documentation.py` passes and `mise run check` exits 0 on the lane head.
