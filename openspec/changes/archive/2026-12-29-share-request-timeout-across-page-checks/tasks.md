# Tasks

## 1. Share one deadline across a page's robots and TDM checks

- [x] 1.1 Measure a per-page deadline in the browser/crawl page loop and pass the remaining
      budget to the page's robots.txt fetch and TDM fetch. Done when the contract tests pass.
- [x] 1.2 Add a fake-clock test showing a slow page robots.txt fetch reduces the same page's TDM
      budget and that a later page keeps its own budget. Done when the contract tests pass.
- [x] 1.3 Update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when
      `check_documentation.py` passes and the full check exits 0 on the lane head.
