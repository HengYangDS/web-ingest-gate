# Design

## Context

`docs/start/first-run.md` lists four `web-ingest` subcommands. `src/web_ingestion/cli.py`
registers `ingest`, `promote`, `prepare-rag`, `validate-workloads`, `verify-receipt`,
`attest-receipt` and `verify-attestation`, and `docs/reference/cli.md` is their reference.
Repeating the list in the start guide creates a second source that went stale when the
verification subcommands were added.

## Goals / Non-Goals

Goals: remove the stale duplicated subcommand list from the start guide and have it point to
the CLI reference.

Non-Goals: listing subcommands in the start guide again, changing the CLI or its reference, or
editing decision records and history.

## Decisions

- Replace the sentence's subcommand enumeration with a link to the CLI reference, so the
  reference stays the only list and the start guide cannot drift from it.

## Risks / Trade-offs

- A reader of the start guide now follows one link for the subcommand names; the guide already
  links the CLI reference in its reading order.

## Migration

None.
