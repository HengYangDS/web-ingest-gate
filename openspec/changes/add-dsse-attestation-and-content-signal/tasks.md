# Tasks

## 1. Content-Signal policy input

- [x] 1.1 Declare `robots.content_signal` in `ingestion-policy.json`, expose it in
      `declarations.py`, parse `Content-Signal` in `policy.evaluate_robots` with group precedence
      and add the content-signal fields to `RobotsDecision`. Done when unit tests cover yes, no,
      unspecified, case, group precedence and a declaration that does not respect `no`.
- [x] 1.2 Refuse a `no` signal under stages `content_signal` / `page_content_signal`, extend the
      refusal schema enum, and record the evaluated `content_signal` object in stage and promotion
      receipts. Done when contract tests show no page is fetched on refusal and a staged receipt
      carries the object with the schema validating it.

## 2. in-toto Statement and DSSE envelope

- [x] 2.1 Add `attestation.py`: DSSE PAE, in-toto Statement v1 for a receipt, envelope signing and
      verification. Done when unit tests cover the PAE example, a round trip, a tampered payload,
      a tampered predicate and a subject-digest mismatch.
- [x] 2.2 Add `web-ingest attest-receipt` and `web-ingest verify-attestation` with refusal
      rendering. Done when CLI tests show a valid envelope verifies and tampered or foreign-key
      envelopes are refused.

## 3. Records, documentation and verification

- [x] 3.1 Add DR-0009 recording the decision and its relation to DR-0008; update
      `docs/reference/contracts.md`, `cli.md` and `CHANGELOG.md`. Done when
      `check_documentation.py` passes.
- [x] 3.2 Run every command of the `mise run check` task on the lane head. Done when each exits 0.
