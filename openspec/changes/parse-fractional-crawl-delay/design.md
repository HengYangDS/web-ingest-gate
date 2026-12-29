# Design

## Context

See [proposal.md](proposal.md). `policy.evaluate_robots` takes `Crawl-delay` from
`urllib.robotparser.RobotFileParser.crawl_delay`, which returns `None` for a fractional value.
`policy.parse_content_signals` already selects the robots.txt groups that apply to the gate's
user agent through `_robots_groups`; the crawl delay has no such parser.

## Goals / Non-Goals

**Goals:**

- Parse whole and fractional decimal `Crawl-delay` values from the applicable robots.txt group
  so the recorded delay and the existing waits honor them.

**Non-Goals:**

- Changing the wait rules or the refusal reasons.
- Defining a new crawl-delay policy beyond the de-facto directive; a value that is not a finite
  non-negative decimal number is ignored as before.

## Decisions

1. **One group selection for robots directives.** `_selected_robots_groups` is extracted from
   `parse_content_signals` (specific matching groups before `*`) and shared by
   `parse_content_signals` and `parse_crawl_delay`, so both read the same applicable group. The
   user-agent match uses the product token before `/`, as `RobotFileParser` does, so the
   directive group and the allow decision agree.
2. **`parse_crawl_delay` accepts an unsigned decimal number.** The helper scans the selected
   groups in order, accepts a value only when it matches digits with an optional decimal
   fraction (ASCII digits, for example `2` or `0.5`) and converts it to a finite float; the last
   valid `crawl-delay` value wins; anything else (a sign, exponent, underscore, missing
   fraction digit, negative, non-finite or malformed value) is ignored. `evaluate_robots` stores
   the parsed value in `RobotsDecision.crawl_delay_seconds`.
3. **No fallback to `RobotFileParser.crawl_delay`.** The helper covers whole and fractional
   values and keeps the recorded delay and the wait decision from one source.

## Risks / Trade-offs

- [A fractional delay becomes a real wait] → the gate is more polite; a delay that leaves no
  room in the request timeout already refuses with `crawl_delay_exceeds_timeout`.
- [Group precedence could differ from urllib] → the group selection is the one `Content-Signal`
  already uses (specific groups before `*`), which is the standard robots.txt precedence.

## Migration

No stored receipts or declarations change shape; `crawl_delay_seconds` stays a float. Receipts
written before this change may show `crawl_delay_seconds: 0.0` for a fractional declaration.
