# Tasks

## 1. Reference prose and docstring

- [x] 1.1 Rewrap the over-100-column prose lines in `docs/reference/cli.md` and
      `docs/reference/contracts.md` at 100 columns without changing wording. Done when both
      files have no non-table prose line over 100 columns and the text is unchanged when
      whitespace is collapsed.
- [x] 1.2 Change the `_verification_parameters` docstring in
      `tests/contract/test_ci_runtime_bootstrap.py` to name the GitHub pipeline. Done when the
      docstring has no plural Forge wording and the tests pass.
- [x] 1.3 Run the format, documentation and test checks. Done when all pass.
