# Proposal

## Why

The 2026-12-26 expert committee listed TDM beside robots and Content-Signal as one of the policy
inputs that an admission predicate must read. The gate reads robots.txt and the Content-Signal
directive; it does not read the W3C TDM Reservation Protocol (TDMRep), so a site that reserves TDM
rights in `tdmrep.json`, a response header or an HTML meta element is admitted as if it had said
nothing.

## What Changes

- `ingestion-policy.json` declares whether a TDM reservation refuses admission
  (`tdm.respect_reservation: true`), and the gate fetches the origin's
  `/.well-known/tdmrep.json`, evaluates the matching `location` rule for the requested path, then
  applies the response `tdm-reservation` header and HTML `<meta name="tdm-reservation">` in the
  spec's processing order.
- A reservation of `1` refuses admission under the `tdm` stage at preflight and `page_tdm` for a
  browser or crawl page; every staged receipt records `tdm_reservation` (value, source, decision)
  and `tdm_sha256`, the digest of the `tdmrep.json` bytes read.
- The stage, promotion, refusal and ingestion-policy schemas gain the new fields and stages.

Not changed: Content-Signal and robots precedence, the `tdm-policy` ODRL document (not fetched or
parsed), EPUB and PDF metadata (not allowed media types), browser and crawl page response headers
and HTML (the Firecrawl adapter returns extracted text only), and the DSSE mapping.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The schemas and references state the contract; `skip_specs: true` applies.

## Impact

`src/web_ingestion/policy.py`, `declarations.py`, `transport.py`, `controller.py`, `staging.py`,
`validation.py`, `system/policies/ingestion-policy.json`, `system/schemas/*.json`,
`docs/reference/contracts.md`, `docs/decisions/`, `CHANGELOG.md` and tests.
