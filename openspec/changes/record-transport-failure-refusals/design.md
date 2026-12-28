# Design

## Context

See [proposal.md](proposal.md). `SafeHttpClient.fetch` calls an injectable transport
(`default_transport` by default) and receives a `RawHttpResponse`; a `urllib.error.HTTPError`
status is returned as a response and turned into `http_status:<code>`, but a connection-level
failure propagates as `OSError` (`URLError`, `TimeoutError`, `ssl.SSLError`) or
`http.client.HTTPException` from the transport call. `IngestionController.preflight` catches
`IngestionError` around `fetch_robots`, `fetch_tdm` and `fetch`, so no refusal receipt is written
for this class of failure.

## Goals / Non-Goals

**Goals:**

- Make every transport failure a safe `IngestionError` that the controller records as a refusal
  receipt under `robots`, `tdm` or `transport`.

**Non-Goals:**

- Distinguishing network error kinds for policy (all are refusals; the receipt records the type).
- Retrying, or changing redirect, byte-budget or status handling.

## Decisions

1. **Wrap at `SafeHttpClient.fetch`.** `try: response = self.transport(current, ...)` catches
   `OSError` and `http.client.HTTPException` and raises
   `IngestionError(f"network_error:{type(exc).__name__}")` with `from exc`. `IngestionError` is
   re-raised unchanged. Wrapping at the transport call site covers both the default transport and
   an injected one, and leaves `default_transport` itself unchanged for its direct callers.
2. **The reason names only the exception type.** The exception text may contain a host, port or
   socket detail; the receipt reason uses only the class name, so no address enters a receipt.
3. **`fetch_robots` and `fetch_tdm` need no change.** They catch `IngestionError` and wrap it as
   `robots_unavailable:<exc>` and `tdm_unavailable:<exc>`; the page fetch already refuses under
   `transport`. The refusal receipt records the wrapped reason.

## Risks / Trade-offs

- [A non-network `OSError` raised by a misbehaving injected transport becomes a refusal] → it is
  still a failure of the transport boundary and recorded as such; the cause is chained for the
  caller.
- [Read errors after a response exists are `http.client.HTTPException`] → included in the same
  wrapper.

## Migration

No stored state changes; receipts written under the previous code are unaffected.
