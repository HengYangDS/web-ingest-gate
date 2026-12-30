# Proposal

## Why

`stage_with_firecrawl` passes the preflight budget left in `timeout_seconds` directly to the
Firecrawl adapter after `firecrawl_runtime` starts the disposable topology. The topology startup
time (Compose `up --wait`, up to the startup timeout) is not subtracted, so wall time can exceed
the caller's `timeout_seconds` by the startup duration after the adapter call already received a
budget that no longer fits.

## What Changes

- `stage_with_firecrawl` takes a keyword `clock: Callable[[], float] = time.monotonic` and
  measures the time spent in `firecrawl_runtime` before constructing the Firecrawl client; the
  adapter call receives the remaining budget after startup.
- When topology startup uses the whole remaining budget, `stage_with_firecrawl` records the same
  `handler`/`request_timeout` refusal receipt and raises `IngestionError("request_timeout")`;
  the context manager's teardown removes the topology first.
- `tests/unit/test_firecrawl_stage_budget.py` uses a fake clock and adds the startup-deduction
  and startup-exhaustion cases.
- `docs/reference/contracts.md` and `CHANGELOG.md` state that topology startup counts against the
  request budget.

Not changed: the preflight deadline, the 180-second topology startup timeout, the zero-budget
refusal before the topology starts, the invoice of the adapter's own timeout, and page-level
deadlines.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`src/web_ingestion/runtime.py`, `tests/unit/test_firecrawl_stage_budget.py`,
`docs/reference/contracts.md`, `CHANGELOG.md`.
