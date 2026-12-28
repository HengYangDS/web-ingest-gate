# Design

## Context

See [proposal.md](proposal.md). In `IngestionController.ingest` the browser/crawl branch calls
`pages = self.browser_handler(request)` after preflight. `FirecrawlClient` raises `RuntimeError`
for an unsuccessful or malformed payload, `OSError` (`URLError`) for a loopback connection
failure, `TimeoutError` (an `OSError`) for a crawl deadline and `json.JSONDecodeError` (a
`ValueError`) for a malformed payload; none is an `IngestionError`, so `_refuse` never runs and
`<stage-root>/refusals/` stays empty. `controller.py` is at 498 effective lines of the 500-line
ceiling, so the change also moves the static extractor's `_trafilatura_version` helper into the
static adapter.

## Goals / Non-Goals

**Goals:**

- An adapter handler failure leaves a signed refusal receipt under `handler` whose reason names
  only the exception type.

**Non-Goals:**

- Recording runtime topology startup or teardown failures as handler refusals.
- Changing the handler interface or the adapter's exception types.

## Decisions

1. **Catch at the handler call in `controller.ingest`.** The call is wrapped in `try` /
   `except (OSError, AdapterError, json.JSONDecodeError, UnicodeDecodeError) as exc` and calls
   `self._refuse(stage_root, request, "handler", f"handler_error:{type(exc).__name__}", workload_id=workload_id, public_target=True)`.
   The reason uses only the class name; the message may hold an endpoint or payload text. The
   Firecrawl adapter raises a dedicated `AdapterError` (a `RuntimeError` subclass in
   `contracts.py`) instead of a bare `RuntimeError`, so the repository's own `IngestionError`,
   `DeclarationError`, `RuntimeFailure` and `ValidationFailure` keep propagating; the
   `ValidationFailure` raised by the runtime-validation isolation probe is not turned into a
   refusal.
2. **Two helpers move out of `controller.py`.** `_trafilatura_version` moves to the static
   adapter as `trafilatura_version` (it reads the `trafilatura` package version), and
   `match_workload` moves to `policy.py` beside `validate_target` (it is an admission
   primitive); `controller.py` imports both, staying under the ceiling.

## Risks / Trade-offs

- [A `JSONDecodeError` or `UnicodeDecodeError` raised by a handler is a refusal] → the adapter's
  payload decoding is part of the handler boundary; the refusal is recorded with the exception
  type. Other `ValueError` and `RuntimeError` subclasses propagate.
- [Runtime topology failures still leave no refusal receipt] → out of scope; they happen before
  the handler call and remain `RuntimeFailure`.

## Migration

No stored state changes; receipts written before this change are unaffected.
