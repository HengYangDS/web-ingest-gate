# Design

## Context

`docs/reference/conventions.md` sets the formatter width at 100 columns and records that Prettier
keeps prose wrapping and leaves embedded code examples as authored. `wrap-reference-prose`
rewrapped the reference prose lines; the fenced blocks, the flow diagram and the decision records
were left as written. A scan of the canonical docs still finds those lines over 100 columns.

## Goals / Non-Goals

Goal: every non-table line in the canonical documentation is at most 100 columns.

Non-Goals: changing any sentence, decision status or link, formatting table rows (Prettier owns
them), or touching captured records.

## Decisions

- The `prepare-rag` command wraps after `--receipt RECEIPT` with a trailing backslash and a
  two-space indented continuation, matching the `ingest` command in the same block.
- The flow diagram wraps after the `explicit promotion ->` arrow so both lines stay under 100
  columns and the chain reads in order.
- Decision prose is refilled at 100 columns; the superseded banner continues on a second
  blockquote line with its `> ` marker. The text is unchanged when whitespace is collapsed.

## Risks / Trade-offs

- Wrapping a fenced example or a decision record changes only line breaks; Markdown rendering
  and links are unchanged.

## Migration

None.
