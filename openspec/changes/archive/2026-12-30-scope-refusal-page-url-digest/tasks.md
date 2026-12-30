# Tasks

## 1. Correct the refusal receipt field contract

- [x] 1.1 Reword the refusal receipt sentence in `docs/reference/contracts.md` to state the page
      URL digest is carried when the refusal names a page URL. Done when the sentence matches
      `staging.record_request_refusal`.
- [x] 1.2 Add a closed-field-set assertion for a preflight refusal receipt in
      `tests/contract/test_refusal_receipts.py`. Done when the test passes.
- [x] 1.3 Run the documentation, format and test checks. Done when all pass.
