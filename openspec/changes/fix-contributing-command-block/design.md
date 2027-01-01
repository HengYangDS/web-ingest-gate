# Design

## Context

The canonical docs name ETHOS commands a contributor runs. A check against the installed `ethos
--help` shows one command that does not exist: `ethos report` in `CONTRIBUTING.md`. A search of
the repository finds that line only there.

## Goals / Non-Goals

Goal: every ETHOS command named in the canonical docs exists in the installed product.

Non-Goals: changing the ETHOS command plane or any other doc sentence.

## Decisions

- Delete the `ethos report` line rather than replace it: `ethos status` already opens the block and
  reports the repository's state and next action.

## Risks / Trade-offs

- If a later ETHOS release adds a `report` command, the line can return; the block stays a short
  guide to the command plane.

## Migration

None.
