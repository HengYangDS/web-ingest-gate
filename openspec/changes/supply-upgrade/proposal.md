# Proposal

## Why

The owner asked on 2026-12-25 and again on 2026-12-30 that every governed repository's pinned
third-party supply move to its latest stable release (C-48). web-ingest-gate's `uv.lock` holds
nine packages that `uv lock --upgrade` moves to newer releases admitted by the repository's
24-hour release-age setting.

## What Changes

- `uv.lock`: refresh to the latest admitted releases (aioftp 0.28.3 → 0.29.0, annotated-types
  0.8.0 → 0.9.0, coverage 7.18.0 → 7.18.1, httpcore2 and httpx2 2.18.2 → 2.18.4, numpy
  2.5.5 → 2.6.0, patchright 1.64.4 → 1.66.1, python-dotenv 1.2.4 → 1.2.5, regex
  2026.12.23 → 2026.12.31; `pyee` leaves as a transitive dependency of patchright).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

`uv.lock` only. No runtime behaviour, API or toolchain pin changes.
