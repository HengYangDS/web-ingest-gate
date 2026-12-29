# Proposal

## Why

`preflight` evaluates robots.txt for the requested URL, fetches the page following every
redirect, and only then evaluates robots.txt and `Content-Signal` for the final URL under
`final_robots` / `final_content_signal`. Two gaps follow: the final destination's page body is
fetched before its robots decision, and intermediate redirect destinations are never evaluated
for robots at all. The contract states that robots is decided before the page is fetched; the
two earlier changes recorded these as known limits.

## What Changes

- `SafeHttpClient.fetch` accepts an optional `robot_check` callback and calls it for each
  redirect destination after target validation and before the destination request is made; a
  callback exception aborts the fetch.
- `preflight` passes a callback that evaluates robots and `Content-Signal` for each redirect
  destination (a destination already evaluated, including the requested URL, is not fetched
  again), records a refusal receipt under the new stages `hop_robots` or `hop_content_signal`
  with the destination as `page_url`, and aborts with a `HopRobotsRefusal` before the
  destination request. The admitted receipt records the last destination's robots decision.
- The old after-fetch `final_robots` evaluation is removed; the refusal schema keeps the old
  `final_robots` and `final_content_signal` stage names for receipts already written and adds
  `hop_robots` and `hop_content_signal` for new refusals.
- Test doubles whose `fetch` the controller calls gain the `robot_check` keyword.

Not changed: crawl page-level robots, TDM handling, the requested URL's pre-fetch robots
decision, `policy_version`, receipt fields and stage-receipt schemas.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/contracts.py`, `src/web_ingestion/transport.py`,
`src/web_ingestion/policy.py`, `src/web_ingestion/controller.py`, `src/web_ingestion/staging.py`,
`system/schemas/refusal-receipt.schema.json`,
`tests/contract/test_final_origin_robots.py`, `tests/contract/test_schema_contracts.py`,
`tests/contract/test_ingestion_contract.py`, `tests/contract/test_refusal_receipts.py`,
`tests/contract/test_tdm_refusal_receipts.py`, `docs/reference/contracts.md`, `CHANGELOG.md`.
