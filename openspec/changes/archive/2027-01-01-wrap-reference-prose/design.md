# Design

## Context

Prettier runs with `proseWrap = "preserve"`, so lines longer than 100 columns are not rewrapped
automatically; the last two Changes left five prose lines in `docs/reference/cli.md` and
`docs/reference/contracts.md` above 100 columns (the sixth, a fenced usage command, is left as
written). The helper docstring in
`tests/contract/test_ci_runtime_bootstrap.py` also kept the plural "the Forge pipelines" after
the GitLab projection was removed.

## Goals / Non-Goals

Goals: wrap those prose lines at 100 columns and make the docstring name the one GitHub pipeline.

Non-Goals: changing any sentence's wording, wrapping tables (Prettier owns their layout) or
fenced blocks, rewrapping decision records and their superseded banners, or changing code
behavior.

## Decisions

- Rewrap each affected paragraph or line pair by joining the wrapped lines and refilling at 100
  columns; the joined text equals the original when whitespace is collapsed, so only line breaks
  move.
- The docstring reads "Return the parameters that ETHOS compiles into the GitHub pipeline."

## Risks / Trade-offs

- None material: Markdown rendering is unchanged and Prettier accepts the preserved wrapping.

## Migration

None.
