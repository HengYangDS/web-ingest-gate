# Tasks

## 1. Record the raw body digest

- [x] 1.1 Add the optional `raw_body_sha256` property to the stage and promotion receipt schemas;
      `_stage_page` and the static route record the SHA-256 of the raw response bytes. Done when
      the static contract test asserts the digest and browser/crawl receipts omit it.
- [x] 1.2 Update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when
      `check_documentation.py` passes and `mise run check` exits 0 on the lane head.
