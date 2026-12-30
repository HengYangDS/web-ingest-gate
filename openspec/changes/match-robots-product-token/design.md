# Design

## Context

`policy._robots_groups` splits robots.txt into groups of agent names and directives.
`_selected_robots_groups(robots_text, agent)` takes `product = agent.split("/", 1)[0].lower()` and
currently keeps a group when any non-`*` agent name is a substring of `product`, falling back to
`*` groups. `parse_crawl_delay` and `parse_content_signals` use it. `evaluate_robots` delegates
allow/disallow to `urllib.robotparser.RobotFileParser().can_fetch(agent, url)`; Python 3.14's
`Entry.applies_to` splits the agent at `/` and tests `agent in useragent` by substring, and
`_find_entry` returns the first matching entry instead of the merged group.

## Goals / Non-Goals

Goals: select robots.txt groups by an exact case-insensitive match of the gate's product token
(the text before `/` in the declared user agent) for allow/disallow, `Crawl-delay` and
`Content-Signal`; merge all groups that match the token.

Non-Goals: changing path-pattern matching (wildcards, `$` and longest match still come from
`urllib.robotparser`), changing the declared user agent, or changing redirect-hop and TDM
behavior.

## Decisions

- `_selected_robots_groups` keeps a group when
  `any(name and name != "*" and name.lower() == product for name in group[0])`; names are
  stripped when parsed and compared case-insensitively, and the product token is read from
  `agent.split("/", 1)[0]` as before.
- `evaluate_robots` collects the selected groups and feeds one `RobotFileParser` a text built
  from them: for each selected group, a `User-agent: <product>` line followed by that group's
  `allow` and `disallow` directives. Calling `can_fetch(product, url)` uses robotparser's exact
  `groups.get(useragent.lower())` lookup, bypassing `applies_to`'s substring match, and its
  merge of entries under the same agent key combines multiple matching groups as RFC 9309
  requires. With no selected group the parser has no rules and `can_fetch` allows, as RFC 9309
  says when no group applies.
- Path matching stays with robotparser's `RuleLine` and `allowance`, so `*`, `$`,
  percent-encoding and longest-match behavior do not change.

## Risks / Trade-offs

- A group whose `user-agent` value is only a substring of the token (for example
  `User-agent: web`) no longer applies; when it disallowed, it refused URLs on the parent code,
  and now the group naming the token decides, otherwise the `*` group when present, otherwise no
  rules apply. This is the intended effect of the contract's exact match and the changelog names
  it.
- A `user-agent` value equal to the full declared user agent (`WebIngestGate/1.0`) decided
  allow/disallow through robotparser's exact key lookup on the parent code, though `Crawl-delay`
  and `Content-Signal` already ignored it; it now matches nothing and the `*` group applies.
  RFC 9309's ABNF allows no `/` in a product token.
- An empty `user-agent` value matched every agent through robotparser's substring rule on the
  parent code and now matches none; RFC 9309's ABNF requires a token. Both flips can turn a
  refusal into an admission on a site whose robots.txt uses the non-conforming values, and the
  contracts reference names them.
- The parser receives only the selected groups' `allow` and `disallow` lines; directives it
  ignores for path matching (`crawl-delay`, `sitemap`) are not passed, which does not change
  `can_fetch`.
- `parse_crawl_delay` and `parse_content_signals` share `_selected_robots_groups`, so the exact
  match changes all three together in one place.

## Migration

None. No tracked declaration or workload names a substring product token.
