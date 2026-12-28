# Proposal

## Why

The refusal contract lists `handler` among the admission refusals that write a signed,
body-redacted refusal receipt. For browser and crawl requests the controller calls the adapter
handler (`browser_handler(request)`) with no try: a Firecrawl transport, runtime or payload
error (`OSError`, `RuntimeError`, `ValueError`) escapes the controller, so the CLI reports a
refusal with no receipt on disk.

## What Changes

- `IngestionController.ingest` wraps the adapter handler call: an `OSError`, the Firecrawl
  adapter's new `AdapterError`, or a JSON/UTF-8 decoding error becomes a refusal under `handler`
  with reason `handler_error:<ExceptionType>` (the exception text is not recorded) and an
  `IngestionError` is raised; other exceptions propagate.
- `_trafilatura_version` moves from `controller.py` to `adapters/static.py` as
  `trafilatura_version`, and `match_workload` moves to `policy.py` (still importable from
  `controller.py`), keeping `controller.py` under the repository's 500 effective-line ceiling.
- A contract test covers handler failures in browser and crawl modes and the signature of the
  refusal receipt.

Not changed: the runtime topology (`firecrawl_runtime`) failures that occur before the handler
call remain `RuntimeFailure` and are not handler refusals; the refusal-receipt schema and its
stages are unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The refusal contract already lists `handler`; `skip_specs: true` applies.

## Impact

`src/web_ingestion/controller.py`, `src/web_ingestion/policy.py`,
`src/web_ingestion/adapters/static.py`,
`tests/contract/test_handler_failure_refusals.py`, `docs/reference/contracts.md`, `CHANGELOG.md`.
