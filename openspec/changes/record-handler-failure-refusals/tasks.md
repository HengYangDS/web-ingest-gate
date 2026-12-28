# Tasks

## 1. Record handler failure refusals

- [x] 1.1 Wrap the handler call in `controller.ingest` as `handler_error:<Type>` and move
      `_trafilatura_version` to `adapters/static.py`; add
      `tests/contract/test_handler_failure_refusals.py`. Done when the new tests pass.
- [x] 1.2 Update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when
      `check_documentation.py` passes and `mise run check` exits 0 on the lane head.
