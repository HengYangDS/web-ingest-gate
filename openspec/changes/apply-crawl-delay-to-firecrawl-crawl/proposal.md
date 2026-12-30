# Proposal

## Why

For a crawl request the Firecrawl crawl job fetches several pages of the site after the
preflight, but the gate sends it no crawl delay. The admitted robots decision may declare a
positive crawl delay, and the gate already waits it for its own page request; the pages the
Firecrawl crawler fetches are not paced by it. Firecrawl's crawl API accepts a top-level
`delay` (seconds between scrapes, forcing concurrency 1), and the adapter does not send it.

## What Changes

- `FirecrawlClient.crawl` takes keyword `delay: float | None = None` and adds `delay` to the
  crawl request payload only when it is given.
- `stage_with_firecrawl` computes the admitted robots decision's crawl delay through
  `crawl_delay_allowed` for a crawl request and passes it to `FirecrawlClient.crawl` as `delay`
  when it is positive; browser mode keeps a plain `scrape` call and sends no delay.
- `tests/unit/test_firecrawl_client.py` and `tests/unit/test_firecrawl_stage_budget.py` cover
  the sent delay, the omitted delay, and the crawl-mode hand-off.

Not changed: the preflight crawl-delay wait and redirect hop waits, the `scrape` call, the
request timeout budget, the robots or TDM checks, and the crawl payload's other options.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/adapters/firecrawl.py`, `src/web_ingestion/runtime.py`,
`tests/unit/test_firecrawl_client.py`, `tests/unit/test_firecrawl_stage_budget.py`,
`docs/reference/contracts.md`, `CHANGELOG.md`.
