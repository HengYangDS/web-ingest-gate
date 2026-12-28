# Tasks

## 1. Record transport failure refusals

- [x] 1.1 Wrap transport `OSError` and `http.client.HTTPException` in `SafeHttpClient.fetch` as
      `network_error:<Type>`; add the `http` import allowlist entry and the transport/robots/tdm
      refusal tests. Done when the new contract tests pass.
- [x] 1.2 Update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when
      `check_documentation.py` passes and `mise run check` exits 0 on the lane head.
