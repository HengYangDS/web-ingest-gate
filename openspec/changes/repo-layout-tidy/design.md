# Design

## Context

The repository declares its layout in `docs/architecture/controlled-web-ingestion-topology.md`
and in `.ethos/profile.toml`; `tools/ci/check_documentation.py` and
`tools/ci/check_source_topology.py` enforce parts of it. Earlier Changes decided that the
captured records under `docs/evidence/chronicle/` and `docs/history/` keep their paths because
`evidence/claims/` and `.gitattributes` name them (the `align-docs-with-ethos-role-homes` Change,
2026-12-30), that DR-0001 to DR-0005 are superseded historical records and
`research:knowledge-systems:web-ingest-gate` is the Research domain prefix
(rename-to-web-ingest-gate, 2026-12-26), and that the runtime inputs declared in
`system/surfaces.toml` were declared together because ETHOS admits an environment variable only
through that declaration (screen-surface-output, 2026-12-21). Those decisions stand.

## Goals / Non-Goals

Goals: make the documentation gate cover every `docs/` directory and refuse an undeclared one,
make the benchmark case table live with its only reader, make the material paths and runtime
input declarations state what the repository actually holds, and remove tracked residue.

Non-Goals:

- Moving the captured records under `docs/evidence/chronicle/`, `docs/history/`, `docs/plans/`
  or rewriting the claims that name them.
- Moving the top-level `evidence/` record root; `.ethos/profile.toml` declares it as the
  repository's ETHOS record root.
- Rewriting decision subjects or adding empty `docs/governance/` or `docs/research/` homes.
- Adding `docs/_meta/taxonomy.toml`; prune-unread-documents (2026-12-10) removed it because no
  reader uses it.
- Changing the `FIRECRAWL_ENDPOINT` declaration or the product code.

## Decisions

- `CANONICAL` in `check_documentation.py` becomes the complete set of first-level `docs/`
  directories (`architecture`, `decisions`, `evidence`, `guides`, `history`, `plans`,
  `reference`), and the gate also reads the top-level `docs/*.md` page, so the index page's
  front matter and links are covered. A missing declared root and an undeclared existing root
  are both failures, so the gate is a closed contract rather than a subset. The scan is a module
  function taking the documentation root, so the test covers each failure with a temporary tree.
- The case table moves to `tools/benchmark/framework-comparison-cases.json`; `load_case` reads it
  relative to its own module, so the tool owns both the table and its reader. The topology table
  for `system/projections/` stays as written because it now matches the directory. The file is
  declared `ethos-role=data` in `.gitattributes`: under `tools/** ethos-role=tooling` ETHOS treats
  a non-code file as an unqualified code subject the static-analysis provider cannot claim, and
  the first proof of this Change reported it unclaimed.
- `.ethos/profile.toml` material paths list the documentation index, every canonical document
  home and every evidence class, the three ETHOS and toolchain declarations, `CHANGELOG.md`, the
  contract tests and `openspec/**`. `test_ethos_boundary.py` asserts equality with that closed
  set.
- The topology's `system/surfaces.toml` row and the file's comment name the repository's runtime
  lanes rather than the product alone, because the benchmark lane reads `FIRECRAWL_ENDPOINT`.

## Risks / Trade-offs

- Adding `docs/architecture/**`, `docs/guides/**` and `evidence/benchmarks/**` to material paths
  makes changes to them require an owning active Change; that is the intended contract and this
  Change is the only active one.
- The closed documentation-root set means a future `docs/<home>/` directory, such as
  `docs/governance/` or `docs/research/`, must be added to `CANONICAL` in the same Change that
  creates it; the gate reports it until then.

## Migration

None.
