# Tasks

## 1. Bound the Firecrawl adapter call by the remaining request budget

- [x] 1.1 Extend `Admitted` and `preflight` with the remaining `timeout_seconds`, unpack it in
      `ingest`, and use it in `stage_with_firecrawl` (with the `handler` / `request_timeout`
      refusal when no time remains). Done when the contract tests pass.
- [x] 1.2 Add a fake-clock preflight test for the returned remaining budget and unit tests for
      `stage_with_firecrawl`: adapter timeout uses the remaining budget, `admitted=None` runs
      preflight first, and zero remaining refuses before the topology starts. Done when the
      tests pass.
- [x] 1.3 Update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when
      `check_documentation.py` passes and the full check exits 0 on the lane head.
