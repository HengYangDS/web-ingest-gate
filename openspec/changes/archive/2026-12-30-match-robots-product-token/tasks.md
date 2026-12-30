# Tasks

## 1. Match the gate product token exactly

- [x] 1.1 Select specific robots.txt groups only on an exact case-insensitive product-token match
      and decide allow/disallow from the same merged selected groups. Done when the new contract
      tests pass.
- [x] 1.2 Add `tests/contract/test_robots_user_agent_groups.py` covering foreign substring
      tokens, case-insensitive exact match, merged matching groups and the wildcard fallback.
      Done when the test module passes.
- [x] 1.3 Update `docs/reference/contracts.md` and `CHANGELOG.md`. Done when both state the exact
      product-token match.
