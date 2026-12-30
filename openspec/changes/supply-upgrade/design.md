# Design

## Context

C-48 moves every governed repository's pinned third-party supply to its latest stable release,
respecting the 24-hour release age (R-1). web-ingest-gate's pinned tools in
`.config/mise/config.toml` (python 3.14.11, uv 0.14.0, gitleaks 8.30.1, ETHOS 0.3.0-beta.3) are
current; its `uv.lock` holds packages with newer releases admitted by the repository's own
release-age setting.

## Goals / Non-Goals

Goals: refresh the stale locked packages with `uv lock --upgrade`. Non-goals: changing tool
versions, the ETHOS pin, source code, or dependency constraints.

## Decisions

- Refresh with `uv lock --upgrade` under the repository's own uv configuration, so the declared
  release-age setting is applied by uv itself. If a moved release fails the repository's own
  checks, the failing package is held with a reason in a separate Change rather than pinning
  the whole upgrade.

## Risks / Trade-offs

Some moved releases are minor or major version moves (aioftp 0.28 → 0.29, numpy 2.5 → 2.6,
patchright 1.64 → 1.66) that remain inside their declared constraints; the repository's proof
decides whether they pass.
