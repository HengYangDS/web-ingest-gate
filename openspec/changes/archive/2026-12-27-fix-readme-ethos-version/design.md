# Design

## Context

`README.md` named ETHOS `0.2.0` in its `Status` section while `.config/mise/config.toml` declares
the release the repository actually runs (`0.3.0-beta.2` after `rebind-ethos-0-3-0-beta-2`).

## Goals / Non-Goals

Goals: the README states no specific ETHOS version and tells the reader where the release is
declared.
Non-goals: no pin change, no code, test or other README wording change.

## Decisions

- Remove the version rather than update it: the pin declaration in `.config/mise/config.toml` is
  the single source, and a copy in the README goes stale on every rebind.
- Name the declaration file in the sentence so a reader can find the current release.

## Risks / Trade-offs

- The sentence no longer shows the version at a glance; the reader follows one path to the
  declaration file.
