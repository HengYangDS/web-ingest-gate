# Tasks

## 1. Evaluate TDM reservation

- [x] 1.1 Add the `tdm` declaration, the TDM file/header/meta evaluator and the transport fetch;
      refuse a reservation under `tdm` and `page_tdm` and record `tdm_reservation` and `tdm_sha256`
      in staged receipts. Done when the unit and refusal-receipt tests pass.
- [x] 1.2 Update the stage, promotion, refusal and ingestion-policy schemas, promotion and
      validation checks, and their fixtures. Done when the schema contract tests pass.
- [x] 1.3 Update `docs/reference/contracts.md`, add DR-0010, and update `CHANGELOG.md`. Done when
      `check_documentation.py` passes and `mise run check` exits 0 on the lane head.
