# Tasks

## 1. Report the verified receipt kind

- [x] 1.1 Add `receipt_kind` in `src/web_ingestion/staging.py` naming the three tracked receipt
      kinds and refusing any other signed document. Done when a refusal, staged and promoted
      receipt each map to their kind and a signed non-receipt raises `IntegrityError`.
- [x] 1.2 Report `receipt_kind` from `verify-receipt` in `src/web_ingestion/cli.py` in place of
      `promotion_state`. Done when the command's three fields are `receipt`, `verified` and
      `receipt_kind`.
- [x] 1.3 Extend `tests/contract/test_cli.py` with the kind of staged, promoted and refusal
      receipts and the refusal of a signed non-receipt. Done when the tests pass.
- [x] 1.4 Correct the `verify-receipt` sentence in `docs/reference/cli.md` and record the output
      change under `[Unreleased]` in `CHANGELOG.md`. Done when both match the command.
- [x] 1.5 Run the format, lint, schema, documentation and test checks. Done when all pass.
