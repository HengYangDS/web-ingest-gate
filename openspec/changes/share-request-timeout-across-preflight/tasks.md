# Tasks

## 1. Share one request deadline across the preflight fetches and waits

- [x] 1.1 Add the injectable `clock` to `IngestionController`, measure the preflight deadline,
      apply it to the robots.txt fetch, the delay checks, the TDM fetch, the page fetch and the
      final-origin TDM fetch, and compact the refusal helpers to stay within the line ceiling. Done
      when the contract tests pass.
- [x] 1.2 Make existing crawl-delay tests deterministic with a zero clock and add fake-clock
      tests for the shared budget (robots.txt and TDM fetch and the wait reduce the page
      timeout), the post-TDM delay refusal, and the final-origin TDM fetch budget. Done when the
      contract tests pass.
- [x] 1.3 Update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when
      `check_documentation.py` passes and the full check exits 0 on the lane head.
