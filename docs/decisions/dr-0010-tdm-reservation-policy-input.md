---
subject: web-ingest-gate:decision:tdm-reservation-policy-input
role: decision
state: canonical
decision_id: DR-0010
decision_status: accepted
date: 2026-12-28
relations:
  governed_by: dr-0006-web-ingest-gate-position.md
  updates: dr-0009-dsse-attestation-and-content-signal.md
  informs: dr-0007-admission-contract-enforcement.md
---

# DR-0010: TDM reservation is a policy input

## Context

The expert committee of 2026-12-26 listed TDM beside robots and Content-Signal as a policy input an
admission predicate must read. DR-0009 added Content-Signal. On 2026-12-28 the owner instructed to
continue with the next item (「继续推进下一项」). The W3C TDM Reservation Protocol declares `tdm-reservation`
(`1` rights reserved, `0` not reserved) in the origin's `/.well-known/tdmrep.json`, the response
header and the HTML meta element, in that processing order.

## Decision

- `ingestion-policy.json` declares `tdm.respect_reservation: true`; a reservation of `1` in the
  final value refuses admission under `tdm` at preflight and under `page_tdm` for a browser or
  crawl page whose origin file reserves its path. The final value folds, in order, the origin file
  matched against the final URL path, the `tdm-reservation` header of every response hop, and the
  HTML meta. A missing file (404) is an empty file; another fetch failure refuses under `tdm` and
  `page_tdm`. With `respect_reservation: false` the file is not fetched and admission is not
  refused.
- Every staged and promotion receipt records `tdm_reservation` (value `1`, `0` or `unspecified`;
  source `file`, `header`, `meta` or `none`; decision `allowed`) and `tdm_sha256`, the digest of the
  `tdmrep.json` bytes read. Promotion refuses a record whose decision is not allowed.
- The `tdm-policy` ODRL document is not fetched or parsed, and EPUB and PDF metadata are out of
  scope because neither is an allowed media type. A browser or crawl page different from the
  fetched final URL applies only its origin's file rule, because the Firecrawl adapter returns
  extracted text without response headers or HTML.

## Alternatives Rejected

- **Record TDM reservation without refusing:** rejected; a declared reservation of rights would be
  recorded but not change admission. A site that treats the signal as advisory can set
  `respect_reservation` to false in the declaration.
- **Fetch and parse the `tdm-policy` ODRL document to seek a licence:** rejected; the gate does not
  negotiate authorisation, and the policy document is a separate input with its own vocabulary.
- **Fail closed when `tdmrep.json` is malformed or carries an invalid value:** rejected; the
  protocol defines an invalid value as unset, so the earlier layer's value stands and a malformed
  file leaves the reservation unset. Only a fetch failure other than 404 refuses.

## Consequences and Boundary

Receipts staged under the previous declaration carry the previous `policy_version` and are not
promoted after the upgrade. Browser and crawl pages do not expose their own response headers or
HTML meta to the gate. The receipt records no legal conclusion.

## Evidence and Revisit

Decided by the repository owner on 2026-12-28. Revisit if the adapter contract carries response
headers per page or a consumer needs the `tdm-policy` URL recorded.
