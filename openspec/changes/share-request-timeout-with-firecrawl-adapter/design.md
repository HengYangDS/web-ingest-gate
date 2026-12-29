# Design

## Context

`IngestionController.preflight` measures `started = self.clock()` and uses `left()` so every
fetch in the preflight sequence shares `request.timeout_seconds`. `Admitted` currently carries
the page fetch, robots decision, TDM decision and workload id. `runtime.stage_with_firecrawl`
constructs `FirecrawlClient(endpoint, timeout_seconds=request.timeout_seconds)` inside the
disposable topology and hands the controller's `ingest` the same `admitted` tuple.

## Goals / Non-Goals

Goals: bound the Firecrawl adapter call by the time left in `request.timeout_seconds` after the
preflight fetch sequence, and refuse before allocating the topology when none remains.

Non-Goals: counting topology startup against the timeout; changing page-level per-page
deadlines; injecting a clock into `FirecrawlClient`; new receipt fields or schemas.

## Decisions

- Extend `Admitted` to a 5-tuple whose last field is `max(0.0, left())` at the end of
  `preflight`. `IngestionController.ingest` unpacks five names (the static route ignores the
  remaining field).
- `stage_with_firecrawl`, when `admitted` is None, calls
  `IngestionController().preflight(request, stage_root=stage_root)` first so admission happens
  before the topology starts, as the CLI already orders it. When the remaining budget is zero it
  calls `record_request_refusal` with stage `handler`, reason `request_timeout`, the admitted
  workload id and `public_target=True`, then raises `IngestionError("request_timeout")`.
- Otherwise it builds `FirecrawlClient(endpoint, timeout_seconds=remaining)` after the topology
  is ready, so startup time is not subtracted; the adapter's own crawl loop and request timeouts
  use that budget.

## Risks / Trade-offs

- A preflight that leaves a very small positive budget gives the adapter a proportionally small
  timeout; the adapter's timeout surfaces as a handler refusal through the existing error path.
- `Admitted` is an internal tuple alias; tests that supply `admitted` construct five-field
  tuples. The zero-budget refusal writes `public_target=True` because every production caller
  passes preflight output, which has already validated the target.
- A default-budget preflight still leaves topology startup outside the timeout; this matches the
  existing runtime startup timeout constant.

## Migration

None. Defaults and receipt formats are unchanged.
