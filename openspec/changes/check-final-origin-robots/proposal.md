# Proposal

## Why

Robots is evaluated for the requested URL's origin before the page fetch. When the page
redirects to another origin, the final URL's origin robots.txt (Disallow or a refused
`Content-Signal`) is never read: the final page on the other origin is admitted and staged with
the first origin's robots decision. Confirmed by a cross-origin redirect to an origin whose
robots.txt disallows everything (admitted).

## What Changes

- After the page fetch, when the final URL's origin differs from the requested origin,
  `preflight` fetches and evaluates the final origin's robots.txt (with `Content-Signal`) and
  refuses under `robots` or `content_signal` if it denies; the admitted receipt records that
  final robots decision, its digest and the crawl delay instead of the requested origin's.
- A robots or content-signal refusal at the final URL adds the `final_robots` and
  `final_content_signal` refusal stages, with the final URL recorded as `page_url`; a robots
  fetch failure at the final URL is refused under `final_robots`.
- The final-URL robots check runs before the media-type check, and also applies to a same-origin
  redirect to a different path and to a scheme change.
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
