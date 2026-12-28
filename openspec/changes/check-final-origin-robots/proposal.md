# Proposal

## Why

Robots is evaluated for the requested URL's origin before the page fetch. When the page
redirects to another origin, the final URL's origin robots.txt (Disallow or a refused
`Content-Signal`) is never read: the final page on the other origin is admitted and staged with
the first origin's robots decision. Confirmed by a cross-origin redirect to an origin whose
robots.txt disallows everything (admitted).

## What Changes

- After the page fetch, when the final URL differs from the requested URL after canonicalization
  (another origin, scheme or path), `preflight` fetches and evaluates robots.txt for the final
  URL (with `Content-Signal`) before the media-type check. A fetch failure or a disallowed result
  refuses under `final_robots`, a refused signal under `final_content_signal`, with the final
  URL recorded as `page_url`; the admitted receipt records that final robots decision, its
  digest, the crawl delay and the content signal instead of the requested URL's.
- The TDM file of the final origin is already fetched after a cross-origin redirect.
  No receipt field or schema shape changes beyond the two new refusal stage names.

Not changed: the robots check before the page fetch (it still guards the fetch of the requested
URL), crawl page-level robots, the TDM precedence and `policy_version` (`policy_version` does
not change because no declaration changes).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/controller.py`, `src/web_ingestion/policy.py`,
`system/schemas/refusal-receipt.schema.json`,
`tests/contract/test_refusal_receipts.py`, `docs/reference/contracts.md`, `CHANGELOG.md`.
