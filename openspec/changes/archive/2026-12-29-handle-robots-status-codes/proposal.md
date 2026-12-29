# Proposal

## Why

`SafeHttpClient.fetch_robots` treats only a 404 status as an absent robots.txt file; any other
non-2xx status raises `robots_unavailable:<status>` and refuses admission. RFC 9309 §2.3.1
defines the access results differently: a 4xx status is _unavailable_ (the crawler may access
any resource), and a 5xx status is _unreachable_ (the crawler must assume complete disallow).
The gate also caps the robots.txt read at 256 KiB while RFC 9309 §2.5 requires a parsing limit
of at least 500 KiB. The 2026-12-26 expert committee named these robots semantics (4xx/5xx) as
an open gap.

## What Changes

- A robots.txt fetch answered with a 4xx status (400–499) is an unavailable file: the gate
  evaluates empty rules (access allowed under robots), with the empty-file digest, as it already
  does for 404.
- A robots.txt fetch answered with a 5xx status (500–599) is unreachable: the gate assumes
  complete disallow and returns a disallowed robots decision with reason
  `robots_unreachable:http_status:<code>`; the controller refuses under the same stage as any
  other robots decision (`robots`, `final_robots` or `page_robots`) and writes the refusal
  receipt.
- The robots.txt read budget rises from 256 KiB to 512 KiB, above the RFC 9309 §2.5 minimum.

Not changed: robots group precedence, `Content-Signal`, TDM, the policy declarations and
`policy_version`, other robots fetch failures (`robots_unavailable:...` for network errors,
invalid URLs, redirect limits, byte budget and blocked addresses), the receipt schema and the
crawl page-level robots stage names.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/transport.py`, `tests/contract/test_robots_status_codes.py`,
`tests/contract/test_final_origin_robots.py`, `docs/reference/contracts.md`, `CHANGELOG.md`.
