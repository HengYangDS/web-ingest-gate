# Tasks

## 1. Send the admitted crawl delay to the Firecrawl crawl job

- [x] 1.1 Add `delay` to `FirecrawlClient.crawl` and include it in the crawl payload only when
      given. Done when the adapter unit tests pass.
- [x] 1.2 Pass the admitted robots crawl delay from `stage_with_firecrawl` for crawl requests.
      Done when the stage budget tests pass.
- [x] 1.3 Add adapter and stage tests for the delay hand-off and omission. Done when both test
      modules pass.
- [x] 1.4 Update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when both describe the
      crawl delay sent to the Firecrawl crawl job.
