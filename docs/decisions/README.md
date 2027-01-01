---
subject: web-ingest-gate:docs:decisions
role: index
state: canonical
relations:
  part_of: ../README.md
---

# Decision Records

Purpose: list the decision records of Web Ingest Gate by number, with the status of each
and the day it was decided.

See also: the Docs Registry contract that the installed ETHOS product ships as
`docs/governance/docs-registry.md`, which `ethos status --json` names among the documentation
sources; it fixes this page's form and the metadata, body and marks of each record.

| Record                                                                                                                                 | Status                       | Date       |
| -------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- | ---------- |
| [DR-0001: Adopt ETHOS as governance, not runtime ownership](dr-0001-ethos-adopter-boundary.md)                                         | Accepted, updated by DR-0005 | 2026-10-14 |
| [DR-0002: Separate the published root from the ETHOS authoring train](dr-0002-delivery-train-boundary.md)                              | Accepted, updated by DR-0005 | 2026-10-14 |
| [DR-0003: Operate GitHub and GitLab as independent delivery planes](dr-0003-dual-hosted-delivery.md)                                   | Superseded by DR-0005        | 2026-10-14 |
| [DR-0004: Controlled Web Ingestion is the repository identity](dr-0004-controlled-web-ingestion-position.md)                           | Superseded by DR-0006        | 2026-10-14 |
| [DR-0005: GitHub is the sole hosted delivery plane](dr-0005-github-sole-hosted-delivery.md)                                            | Accepted                     | 2026-12-23 |
| [DR-0006: Web Ingest Gate is the admission gate and redacted-evidence contract](dr-0006-web-ingest-gate-position.md)                   | Accepted                     | 2026-12-26 |
| [DR-0007: The admission contract is enforced in code](dr-0007-admission-contract-enforcement.md)                                       | Accepted                     | 2026-12-26 |
| [DR-0008: The repository stays conditional on a named consumer until the review of 2027-03-26](dr-0008-consumer-conditional-status.md) | Accepted, updated by DR-0009 | 2026-12-27 |
| [DR-0009: Receipts map to in-toto/DSSE and Content-Signal is a policy input](dr-0009-dsse-attestation-and-content-signal.md)           | Accepted, updated by DR-0010 | 2026-12-28 |
| [DR-0010: TDM reservation is a policy input](dr-0010-tdm-reservation-policy-input.md)                                                  | Accepted                     | 2026-12-28 |

Accepted: in force. Superseded: a later record replaced it whole. Deprecated: no longer in force,
with no successor. Rejected: a ruling not to adopt, in force. A record that updates another
replaces or adds to a marked part of it.
