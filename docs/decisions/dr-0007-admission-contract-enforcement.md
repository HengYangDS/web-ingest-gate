---
subject: web-ingest-gate:decision:admission-contract-enforcement
role: decision
state: canonical
decision_id: DR-0007
decision_status: accepted
date: 2026-12-26
relations:
  governed_by: dr-0006-web-ingest-gate-position.md
  current_owner:
    - ../../src/web_ingestion/controller.py
    - ../../system/schemas/stage-receipt.schema.json
---

# DR-0007: The admission contract is enforced in code

## Context

DR-0006 narrowed the repository to the admission gate and redacted-evidence contract and recorded
that behavior fell short of it. The expert committee of 2026-12-26 confirmed the gaps: receipts
carried constant admission decisions, the authorized-workload allowlist was not read on `ingest`,
runtime policy declarations were never read, crawl admitted only the entry URL, receipts were
unsigned and `promote` accepted any field-valid JSON. The owner chose to close the contract gaps
first and then find a named consumer.

## Decision

The declared contract is enforced by the runtime:

- Admission requires a matching entry in `system/policies/authorized-workloads.json` on canonical
  URL, purpose, mode, page budget and a timeout within the entry's bound; the receipt records the
  `workload_id`.
- `ingestion-policy.json` and `routing.json` are read at runtime for allowed schemes, allowed media
  types, user agent, modes, routes and per-mode page limits; receipts record `policy_version`, the
  digest of the three declarations.
- Robots.txt is fetched and evaluated before the page request; the robots decision, reason, file
  digest and crawl delay are recorded, not constants.
- Every admission refusal writes a signed, body-redacted refusal receipt under
  `<stage-root>/refusals/` before the request is refused.
- Crawl returns every extracted page and admits each page on its own target and robots decision;
  each admitted page is staged as its own receipt and each denied page leaves a refusal receipt.
- Each staged and promoted receipt is signed with a per-stage-root Ed25519 issuer key; an offline
  `web-ingest verify-receipt` command checks it against the exported public key, and `promote`
  refuses an unsigned, tampered or wrong-policy-version receipt.
- Benchmark libraries stay in the `benchmark` dependency group and out of runtime dependencies.

## Alternatives Rejected

- **Leave the gaps to documentation:** rejected; the committee showed a receipt that states a
  constant as a decision proves nothing.
- **One receipt per crawl request with a page list:** rejected; promotion and content digests act
  on one content hash, so one receipt per admitted page keeps the promotion boundary exact.
- **Externally anchored timestamps or a transparency log now:** deferred; the per-stage-root issuer
  key gives tamper evidence and offline verification without naming a trust operator before a
  consumer exists.

## Consequences and Boundary

A request that does not repeat an authorized workload entry is refused with
`workload_not_authorized`. Local stage roots now hold a private issuer key; losing it prevents
verifying older receipts from that root. Existing local staged receipts without a signature cannot
be promoted and are re-ingested. Receipts still make no legal or regulatory claim, and the sinkless
bridge is unchanged.

## Evidence and Revisit

Decided by the repository owner on 2026-12-26 after the expert committee report; the Change
`close-ingest-gate-contract-gaps` carries the implementation and its tests. Revisit when a named
consumer requires an external time anchor or key distribution.
