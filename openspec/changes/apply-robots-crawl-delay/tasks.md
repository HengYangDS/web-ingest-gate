# Tasks

## 1. Honor robots.respect_crawl_delay

- [x] 1.1 Add `declarations.respect_crawl_delay()` and require `robots.respect_crawl_delay` in
      the policy schema. Done when the schema and declaration tests pass.
- [x] 1.2 In `preflight`, wait the robots crawl delay before the page fetch when the
      declaration is true, and refuse under `robots` with `crawl_delay_exceeds_timeout` when the
      delay exceeds `request.timeout_seconds`; add the injectable `sleep`. Done when the
      contract tests pass.
- [x] 1.3 Update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when
      `check_documentation.py` passes and the full check exits 0 on the lane head.
