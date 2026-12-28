# Proposal

## Why

The contract says every admission refusal writes a signed, body-redacted refusal receipt. The
public HTTP transport raises a bare `OSError` (for example `urllib.error.URLError`, `TimeoutError`
or `ssl.SSLError`) when a connection fails before a status line arrives. The controller catches
only `IngestionError`, so that failure leaves no refusal receipt and the CLI reports a refusal
with no record on disk; the designated FAIL stages `transport`, `robots` and `tdm` exist for
exactly this case.

## What Changes

- `SafeHttpClient.fetch` turns an `OSError` or `http.client.HTTPException` raised by the transport
  into `IngestionError("network_error:<ExceptionType>")`, keeping the cause chained and the
  message free of any address.
- `fetch_robots` and `fetch_tdm` already wrap `IngestionError`, so a network failure is refused
  under `robots` and `tdm` with their existing `*_unavailable:network_error:...` reasons, and a
  page fetch failure is refused under `transport`; every case now leaves a refusal receipt.
- Tests cover the wrapper, each of the three refusals and the absence of the address in the
  receipt.

Not changed: retry policy (none), the redirect hop logic, the refusal-receipt schema, the
`policy_version` and the transport dependency on `certifi`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The refusal contract already states every refusal writes a receipt; `skip_specs: true`
applies.

## Impact

`src/web_ingestion/transport.py`, `tests/contract/test_ethos_boundary.py` (new `http` import),
`tests/contract/test_transport_failure_refusals.py`, `docs/reference/contracts.md`,
`CHANGELOG.md`.
