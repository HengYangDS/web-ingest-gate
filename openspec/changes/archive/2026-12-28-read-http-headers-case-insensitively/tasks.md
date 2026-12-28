# Tasks

## 1. Read response headers without regard to case

- [x] 1.1 Add `header_value` to `contracts.py` and use it for `Location`, `Content-Type` and the
      TDM header and meta checks; add `tests/contract/test_header_case.py`. Done when the new
      tests pass.
- [x] 1.2 Update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when
      `check_documentation.py` passes and `mise run check` exits 0 on the lane head.
