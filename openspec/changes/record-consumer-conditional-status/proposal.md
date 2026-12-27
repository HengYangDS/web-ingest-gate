# Proposal

## Why

The 2026-12-26 expert committee made the repository's continuation conditional on a named consumer.
The owner chose the recommended route on 2026-12-27: keep the product conditional, ask the named
consumer for further use, and review the condition on 2027-03-26 without a scheduled task. The
review date and the criteria lived only in local evidence; a decision record makes them durable
and findable in the repository.

## What Changes

- Add `docs/decisions/dr-0008-consumer-conditional-status.md`: the conditional status, the review
  date `2027-03-26`, the keep and archive criteria, and the statement that no scheduled task is
  created.
- Add the record to the table in `docs/decisions/README.md`.
- Add one line under `CHANGELOG.md` `Unreleased`.

No behavior, policy, schema or pin change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None (`skip_specs: true`).

## Impact

- One new decision record, one index row and one changelog line.
