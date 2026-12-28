# Tasks

## 1. Record malformed URL refusals

- [x] 1.1 Catch parse `ValueError` in `validate_target` as `invalid_url`, remove the pre-loop
      canonicalization in `validate_redirect_chain`, update the CLI invalid-port test and add
      `tests/contract/test_invalid_url_refusals.py`. Done when the new tests pass.
- [x] 1.2 Update `docs/reference/contracts.md`, the `cli.py` refusal comment and `CHANGELOG.md`.
      Done when `check_documentation.py` passes and `mise run check` exits 0 on the lane head.
