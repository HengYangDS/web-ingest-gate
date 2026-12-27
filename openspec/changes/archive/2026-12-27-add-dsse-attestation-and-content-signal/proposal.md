# Proposal

## Why

The expert committee of 2026-12-26 recommended mapping receipts to in-toto/DSSE and reading the
Content Signals Policy as a policy input. DR-0008 deferred both until a named consumer asks; the
owner instructed on 2026-12-28 to do them now. A compliance buyer receives an attestation in a
standard envelope it can verify with common tooling, and a site's `Content-Signal` declaration
becomes an admission decision recorded in the receipt instead of an ignored robots.txt directive.

## What Changes

- `robots.txt` evaluation reads the `Content-Signal` directive (search, ai-input, ai-train, values
  yes/no) with robots.txt group precedence. `ingestion-policy.json` declares which signal applies to
  this gate (`ai-input`) and whether a `no` refuses admission. A refused signal writes a refusal
  receipt under stage `content_signal` (or `page_content_signal` for a crawl page, which is not
  staged) and a preflight refusal fetches no page. Every staged receipt carries the evaluated
  `content_signal` object.
- A new offline `web-ingest attest-receipt` maps one signed receipt to an in-toto Statement v1
  wrapped in a DSSE envelope, signed with the stage-root issuer key over the DSSE
  pre-authentication encoding. `web-ingest verify-attestation` verifies the envelope and the
  mapping against a public key file.
- A new decision record states the owner's decision and its boundary against DR-0008.

Not changed: the canonical signed receipt and its schema, the existing commands, the refusal
receipt's fields, the promotion flow, the bridge, the Firecrawl runtime and the recorded evidence.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The schemas and references state the contract; `skip_specs: true` applies.

## Impact

`src/web_ingestion/` (new `attestation.py`; changes in `policy.py`, `declarations.py`,
`controller.py`, `staging.py`, `cli.py`), `system/schemas/` (stage and promotion receipts,
`refusal-receipt`), `system/policies/ingestion-policy.json`, `docs/decisions/`, `docs/reference/`,
`CHANGELOG.md` and tests. `policy_version` changes, so a receipt staged under the previous
declaration cannot be promoted after the upgrade.
