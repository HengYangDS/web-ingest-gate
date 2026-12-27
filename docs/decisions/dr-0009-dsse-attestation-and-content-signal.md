---
subject: web-ingest-gate:decision:dsse-attestation-and-content-signal
role: decision
state: canonical
decision_id: DR-0009
decision_status: accepted
date: 2026-12-28
relations:
  governed_by: dr-0006-web-ingest-gate-position.md
  updates: dr-0008-consumer-conditional-status.md
  informs: dr-0007-admission-contract-enforcement.md
---

# DR-0009: Receipts map to in-toto/DSSE and Content-Signal is a policy input

## Context

The expert committee of 2026-12-26 recommended mapping receipts to in-toto/DSSE and reading the
Content Signals Policy as a policy input. DR-0008 deferred both until a named consumer asks. On
2026-12-28 the owner instructed to do that recommendation now
(「现在做委员会第 4 条：in-toto/DSSE 映射和 Content-Signal 接入」).

## Decision

- A signed receipt maps on demand to an in-toto Statement v1 (one subject named by `final_url` with
  the `content_sha256` digest, the receipt as predicate) wrapped in a DSSE envelope signed by the
  stage-root issuer key over the DSSE pre-authentication encoding. The attest-receipt command
  derives the envelope; the verify-attestation command verifies it offline. The canonical receipt
  remains the stored record; the envelope is not persisted beside it.
- `ingestion-policy.json` declares the signal this gate answers to (`ai-input`) and that a `no`
  refuses admission (`respect_no: true`). The robots evaluation reads the `Content-Signal`
  directive with robots.txt group precedence; a refused signal writes a refusal receipt under
  `content_signal` or `page_content_signal`, and a staged receipt records the evaluated signal,
  value and decision.

This replaces only the deferral of those two items in DR-0008; the consumer-conditional status and
the review of 2027-03-26 stay in force.

## Alternatives Rejected

- **Persist a DSSE envelope beside every staged receipt:** rejected; a second stored copy of the
  same facts would become a parallel authority and go stale when the mapping changes. Derivation on
  demand keeps the signed receipt the only stored record.
- **Record Content-Signal as receipt metadata without refusing:** rejected; a declared `no` would be
  recorded but not respected, so the policy input would not change admission. A site that prefers
  advisory signals can set `respect_no` to false in the declaration.
- **Add a DSSE signer library or a Sigstore bundle:** rejected for now; the encoding and envelope
  are small, `cryptography` is already the runtime dependency, and key distribution and external
  anchors stay out of scope as DR-0007 records.

## Consequences and Boundary

Receipts staged under the previous declaration carry the previous `policy_version` and are not
promoted after the upgrade. External time anchors, transparency logs and key distribution remain
out of scope as DR-0007 and DR-0008 record.

## Evidence and Revisit

Decided by the repository owner on 2026-12-28. Revisit if a consumer needs an external anchor or a
different predicate type.
