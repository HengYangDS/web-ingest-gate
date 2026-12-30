# Proposal

## Why

ETHOS declares seven role homes for a documentation root (`governance`, `architecture`,
`reference`, `guides`, `decisions`, `research`, `plans`) and maps each page role to its home
(`how-to` and `tutorial` to `guides`, `explanation` to `architecture`, `reference` to
`reference`, `evidence` to `research`). This repository keeps the how-to pages in `docs/start/`
and declares the topology explanation as role `reference` while it lives in `docs/architecture/`.
The ETHOS paradigm records that its role-home check is not implemented yet, and this repository's
own `tools/ci/check_documentation.py` still declares `start` as a canonical root, so the
repository's documentation gate confirms the outdated layout instead of reporting it.

The topology document also carries a stale "Terminal Topology" tree and a documentation kernel
table that names the pre-role-home directories.

## What Changes

- Move `docs/start/` to `docs/guides/` and update the README and documentation index links.
- Change `docs/architecture/controlled-web-ingestion-topology.md` to role `explanation`, replace
  its terminal tree with the repository's actual tracked structure, and replace its documentation
  table with the seven ETHOS role homes plus the captured-record path exception.
- Update `tools/ci/check_documentation.py` canonical roots: `start` is replaced by `guides`.
- Keep `docs/evidence/chronicle/` and `docs/history/` where they are: they are captured records
  named by path in `evidence/claims/` and `.gitattributes`, which the ETHOS role-home rule admits
  as paths that keep their location.

Not changed: decision records, dated evidence content, the evidence claims, the plans and history
records, OpenSpec archives, and the ETHOS product.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`README.md`, `docs/README.md`, `docs/start/` to `docs/guides/`,
`docs/architecture/controlled-web-ingestion-topology.md`, `tools/ci/check_documentation.py`.
