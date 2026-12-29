# Tasks

## 1. Apply RFC 9309 robots.txt status semantics

- [ ] 1.1 In `SafeHttpClient.fetch_robots`, treat a 4xx status as an unavailable file (empty
      rules) and a 5xx status as unreachable (complete disallow with reason
      `robots_unreachable:http_status:<code>`); raise the robots read budget to 512 KiB. Done
      when the contract tests pass.
- [ ] 1.2 Update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when
      `check_documentation.py` passes and the full check exits 0 on the lane head.
