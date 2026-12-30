# Tasks

## 1. Count topology startup against the request timeout budget

- [x] 1.1 Add the `clock` keyword to `stage_with_firecrawl` and subtract startup time from the
      remaining budget before constructing the Firecrawl client. Done when the unit tests pass.
- [x] 1.2 Add tests for startup time deducted from the budget and startup exhausting the budget
      with a refusal after teardown. Done when `tests/unit/test_firecrawl_stage_budget.py`
      passes.
- [x] 1.3 Update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when both say startup
      counts against the request budget.
