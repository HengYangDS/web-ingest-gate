# Tasks

## 1. Parse whole and fractional Crawl-delay values

- [x] 1.1 Extract `_selected_robots_groups`, add `parse_crawl_delay` and use it in
      `evaluate_robots`. Done when the parsing tests pass.
- [x] 1.2 Add tests for fractional values, integer values, invalid/negative/non-finite values,
      specific-group precedence and a fractional wait in the controller. Done when the contract
      tests pass.
- [x] 1.3 Update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when
      `check_documentation.py` passes and the full check exits 0 on the lane head.
