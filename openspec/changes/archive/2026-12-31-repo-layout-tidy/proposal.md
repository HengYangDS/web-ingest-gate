# Proposal

## Why

An audit of the repository's physical layout against its declared topology and its own gates
found several places where the tree, the declarations and the checks disagree:

- `docs/README.md` indexes six of the seven documentation directories; `docs/plans/` is missing.
- `tools/ci/check_documentation.py` reads a hard-coded root list that omits `docs/history/` and
  does not refuse a `docs/` directory outside the list, so a new documentation directory can be
  added without the front-matter and link gate covering it.
- `evidence/.gitkeep` and `evidence/claims/.gitkeep` are tracked although both directories hold
  tracked records.
- `system/projections/framework-comparison-cases.json` is a benchmark input table, not a
  projection: the topology document defines `system/projections/` as the route map and the
  disposable Compose projection, and only `tools/benchmark/run_framework_comparison.py` reads
  the file.
- `.ethos/profile.toml` lists the nonexistent `.ethos/workspace.toml` among its OpenSpec material
  paths and omits `docs/architecture/**`, `docs/guides/**` and `evidence/benchmarks/**`, so a
  change to those homes or records is not attributed as material.
- `system/surfaces.toml` and the topology document say the product reads the runtime inputs, while
  `FIRECRAWL_ENDPOINT` is read only by the benchmark lane.
- `tests/contract/test_cli.py` places the `unittest.main()` guard before its last test class.

## What Changes

- `docs/README.md` links the Plans directory's plan.
- `tools/ci/check_documentation.py` declares `history` among its canonical roots and refuses any
  first-level `docs/` directory outside that closed set; the root scan becomes a function tested
  against a temporary documentation tree.
- Remove the two tracked `.gitkeep` placeholders.
- Move the benchmark case table to `tools/benchmark/framework-comparison-cases.json` beside its
  only reader, declare it `ethos-role=data` in `.gitattributes` so static analysis treats it as
  data and not unqualified tool code, and update that reader; state the benchmark lane's
  ownership in the topology document.
- `.ethos/profile.toml` material paths name every canonical documentation home and every retained
  evidence class, and drop the nonexistent `.ethos/workspace.toml`; the boundary test pins the
  complete set.
- `system/surfaces.toml` and the topology document state that the runtime inputs are the
  repository's runtime lanes' inputs.
- Move the `unittest.main()` guard in `tests/contract/test_cli.py` to the end of the file.

Not changed: the captured records under `docs/evidence/chronicle/`, `docs/history/`,
`docs/plans/` and `evidence/`; the top-level `evidence/` record root; decision subjects; the
`FIRECRAWL_ENDPOINT` declaration; and the ETHOS product.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`docs/README.md`, `tools/ci/check_documentation.py`, `tests/contract/test_documentation_format.py`,
`evidence/.gitkeep`, `evidence/claims/.gitkeep`,
`system/projections/framework-comparison-cases.json` to
`tools/benchmark/framework-comparison-cases.json`,
`tools/benchmark/run_framework_comparison.py`, `.ethos/profile.toml`,
`tests/contract/test_ethos_boundary.py`, `system/surfaces.toml`, `.gitattributes`,
`docs/architecture/controlled-web-ingestion-topology.md`, `tests/contract/test_cli.py`,
`tests/contract/test_source_topology.py`.
