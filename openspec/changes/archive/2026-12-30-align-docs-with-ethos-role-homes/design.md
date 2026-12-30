# Design

## Context

The installed ETHOS paradigm declares `role_homes = ["governance", "architecture", "reference",
"guides", "decisions", "research", "plans"]` and a `role_home` table: `how-to` and `tutorial` to
`guides`, `explanation` to `architecture`, `reference` to `reference`, `evidence` to `research`,
`research` and `findings` to `research`, `decision` to `decisions`, `plan` and `progress` to
`plans`, `policy` to `governance`. Attached
roles (`index`, `template`, `history`) have no home and live with the pages they index, shape or
record. The same contract says no gate reads the role homes yet and admits a machine-read file
that a tool or a requirement names by path.

This repository's `docs/start/` holds role `how-to` pages, the topology page declares role
`reference` while living in `docs/architecture/`, and `tools/ci/check_documentation.py` lists
`start` among the canonical roots. `docs/evidence/chronicle/` and `docs/history/` are
`linguist-vendored` captures named by `evidence/claims/` and `.gitattributes`.

## Goals / Non-Goals

Goals: make the authored documentation roots and page roles match the ETHOS role-home rule, make
the topology document describe the repository as it is, and point the repository's documentation
gate at the corrected roots.

Non-Goals: implementing ETHOS's planned role-home gate in this repository, moving the captured
`docs/evidence/chronicle/` and `docs/history/` records or rewriting their claims, and changing
other repositories or ETHOS.

## Decisions

- `docs/start/` becomes `docs/guides/`; the moved pages keep their content and front matter, and
  every current link to the old path is updated. The plans and archive records keep their
  historical references.
- The topology page keeps its location under `docs/architecture/` and changes its declared role
  from `reference` to `explanation`, the role whose home is `architecture`.
- `docs/evidence/chronicle/` and `docs/history/` keep their paths as captured records named by
  evidence claims and `.gitattributes`; the topology table states that exception rather than
  listing them as current role homes. Their index pages stay with the records they index.
- `check_documentation.py` canonical roots become `architecture`, `decisions`, `evidence`,
  `guides`, `reference` and `plans`.
- The terminal tree is written from `git ls-files` at the change head, so it names every
  top-level carrier and every module under `src/web_ingestion/`.

## Risks / Trade-offs

- External links to `docs/start/...` that this repository does not track will break; no tracked
  consumer outside the plans and archive records names the old path.
- A future ETHOS role-home gate may still report the captured record directories; the repository
  design will then decide whether to move those records or extend the gate's path exception.
- The topology tree is prose and can drift again; the documentation gate checks front matter and
  links, not tree accuracy.

## Migration

`git mv docs/start docs/guides`; update `README.md`, `docs/README.md`, and the documentation gate.
