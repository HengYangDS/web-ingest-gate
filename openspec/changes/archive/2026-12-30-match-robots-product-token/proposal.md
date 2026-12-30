# Proposal

## Why

`docs/reference/contracts.md` says the robots.txt group that applies to the gate is matched on the
gate's user agent product token before `/`, with specific groups before `*`. The declared user
agent is `WebIngestGate/1.0`, so the product token is `WebIngestGate`. Two places select a group
by substring instead:

- `policy._selected_robots_groups` keeps a group when `name.lower() in product`, so a group for
  another crawler's token such as `User-agent: web` or `User-agent: ingest` overrides `*` for the
  gate's `Crawl-delay` and `Content-Signal`.
- `policy.evaluate_robots` passes the full agent string to
  `urllib.robotparser.RobotFileParser.can_fetch`, whose `Entry.applies_to` splits at `/` and then
  matches `agent in useragent` by substring, so allow/disallow rules follow the same wrong group;
  when several substring-matching groups exist, only the first is checked instead of all matching
  groups merged.

RFC 9309 section 2.2.1 requires a case-insensitive match of the product token to the robots.txt
`user-agent` value, compared whole and not by substring, and the merging of all groups that match
the same token.

## What Changes

- `policy._selected_robots_groups` selects a specific group only when a `user-agent` value equals
  the gate's product token case-insensitively.
- `policy.evaluate_robots` decides allow/disallow from the same selected groups with a parser fed
  the product token, so `urllib.robotparser`'s substring match no longer selects groups and
  multiple matching groups are merged.
- New contract tests in `tests/contract/test_robots_user_agent_groups.py` cover foreign substring
  tokens not overriding `*` for allow/disallow, `Crawl-delay` and `Content-Signal`, a
  case-insensitive exact match, and merged matching groups.
- `docs/reference/contracts.md` states the exact product-token match and `CHANGELOG.md`
  `[Unreleased]` records the fix.

Not changed: the wildcard `*` fallback, redirect-hop robots checks, crawl-delay parsing and
waits, TDM handling, and the declared user agent.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/policy.py`, `tests/contract/test_robots_user_agent_groups.py`,
`docs/reference/contracts.md`, `CHANGELOG.md`.
