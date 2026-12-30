# Design

## Context

`build_parser` registers the three `ABSOLUTE_PATH` arguments with `type=Path`, so argparse keeps
whatever the caller passed. The stage store, bridge and validation then resolve a relative path
against the process working directory. `cli.md` already shows `ABSOLUTE_PATH` for these flags,
and argparse usage errors such as an invalid `--mode` choice or a missing required argument exit
with status 2 before any result frame.

## Goals / Non-Goals

Goals: make the parser refuse a relative path for every argument the CLI reference declares as
`ABSOLUTE_PATH`.

Non-Goals: changing the receipt, bridge or validation path handling themselves; requiring
absolute paths for arguments the reference does not declare that way; changing the refusal frame.

## Decisions

- Add `_absolute_path(value: str) -> Path` that returns `Path(value)` when it is absolute and
  otherwise raises `argparse.ArgumentTypeError`; pass it as `type` for the five arguments.
  A path-shape mistake is an argument usage error, like an invalid choice, and argparse exits
  with status 2 before the command runs and writes anything.
- The existing tests that pass absolute `/tmp/...` or `TemporaryDirectory()` paths continue to
  pass unchanged.

## Risks / Trade-offs

- A relative path that previously worked (for example `--stage-root ./stage`) is now rejected;
  the CLI reference already named these arguments `ABSOLUTE_PATH`.
- Symlinked or `..`-bearing paths remain accepted; only the absolute form is required.

## Migration

None.
