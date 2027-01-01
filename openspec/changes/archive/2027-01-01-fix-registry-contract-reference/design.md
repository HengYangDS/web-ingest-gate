# Design

## Context

A scan of the canonical documentation for inline-code paths finds one repo-relative path that does
not exist in this checkout: `docs/governance/docs-registry.md` in `docs/decisions/README.md`. The
installed ETHOS reports that file as a documentation source with origin `product`, so the sentence
needs to name where the contract lives rather than a path in this repository.

## Goals / Non-Goals

Goal: the sentence names the Docs Registry contract and the product that ships it, truthfully.

Non-Goals: copying the contract into this repository, changing the decision table or any record.

## Decisions

- Keep the inline-code path `docs/governance/docs-registry.md` and say the installed ETHOS product
  ships it, since `ethos status --json` reports that source with origin `product`.

## Risks / Trade-offs

- None material; the sentence stays one paragraph within 100 columns.

## Migration

None.
