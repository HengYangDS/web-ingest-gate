---
subject: web-ingest-gate:decision:consumer-conditional-status
role: decision
state: canonical
decision_id: DR-0008
decision_status: accepted
date: 2026-12-27
relations:
  governed_by: dr-0006-web-ingest-gate-position.md
  informs: dr-0007-admission-contract-enforcement.md
---

# DR-0008: The repository stays conditional on a named consumer until the review of 2027-03-26

## Context

The expert committee of 2026-12-26 found the repository's combination of fail-closed admission,
body-redacted receipt and explicit promotion uncommon in its parts and unproved as a product: no
buyer, adoption or audit acceptance existed, and the contract was not yet enforced in code. It
recommended closing the contract gaps first, then finding a named consumer within 90 days, and
otherwise moving to archive evaluation. DR-0007 records the contract enforcement.

On 2026-12-27 the named consumer `data-department-recruitment` ran one authorized static fetch
(`recruitment-spark-releases`), staged one signed receipt and verified it offline. Its session
then reported no second real need for the gate at that time; the next possible point is that
consumer's monthly priority review on 2027-01-22.

## Decision

Web Ingest Gate stays in active, conditional status until the review on **2027-03-26**, 90 days
after the committee report of 2026-12-26. On that date it is kept only if at least one of these
can be cited from a named consumer:

- a second real workload admitted and run;
- a recurring fetch, or a promoted or reused receipt;
- another named repository with a documented need and an owner commitment to use the gate.

Otherwise the repository moves to archive evaluation. No scheduled task or reminder is created;
this record carries the review date and the criteria.

## Alternatives Rejected

- **Archive now:** rejected; the contract shipped on 2026-12-27 and a named consumer ran one
  authorized fetch with an offline-verified receipt.
- **Unconditional continuation:** rejected; the committee's condition rests on the absence of
  proved adoption and audit acceptance.
- **Widen the receipt contract now (in-toto/DSSE mapping, Content-Signal input, time anchors):**
  deferred until a named consumer asks for it, as DR-0007 deferred the external time anchor.

## Consequences and Boundary

Until the review the repository keeps its position and contract, takes the fleet's supply
refreshes as a managed repository, and adds no consumer-driven capability without a named
consumer request. The dated evaluation draft with the criteria, the facts at the start of the
window and the inputs to read stays in the project's local evidence under
`build/evidence/evaluation/`.

## Evidence and Revisit

Decided by the repository owner on 2026-12-27 (「按推荐推进」) after the 2026-12-26 committee report
and the consumer session's answer of 2026-12-27. Revisit on 2027-03-26, or earlier if a named
consumer commits to a second workload.
