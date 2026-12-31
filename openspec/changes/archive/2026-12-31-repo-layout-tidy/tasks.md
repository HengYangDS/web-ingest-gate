# Tasks

## 1. Documentation index and gate

- [x] 1.1 Link the Plans directory in `docs/README.md`. Done when the link resolves under the
      documentation check.
- [x] 1.2 Make `tools/ci/check_documentation.py` cover every `docs/` directory and the top-level
      `docs/*.md` index: add `history` to `CANONICAL`, refuse an undeclared first-level `docs/`
      directory, and extract the scan into a function. Done when the temporary-tree test covers a
      missing root, an undeclared root, missing front matter and broken links.
- [x] 1.3 Add the failing-case test to `tests/contract/test_documentation_format.py`. Done when
      it passes and the repository check passes.

## 2. Declarations and layout

- [x] 2.1 Remove the tracked `evidence/.gitkeep` and `evidence/claims/.gitkeep`. Done when
      `git ls-files '*.gitkeep'` names none.
- [x] 2.2 Move `system/projections/framework-comparison-cases.json` to
      `tools/benchmark/framework-comparison-cases.json`, read it from the tool's own directory
      and declare it `ethos-role=data` so static analysis does not treat it as unqualified tool
      code. Done when a contract test loads every case through `load_case`, checks the carrier
      role and `system/projections/` holds only the route map and the Compose projection.
- [x] 2.3 Align `.ethos/profile.toml` material paths and `tests/contract/test_ethos_boundary.py`
      with the complete set of document homes and evidence classes, dropping
      `.ethos/workspace.toml`. Done when the test asserts the closed set and passes.
- [x] 2.4 State the repository's runtime lanes in `system/surfaces.toml` and the topology
      document, and name the benchmark case table's owner in the topology document. Done when
      both match the code.

## 3. Test module layout and verification

- [x] 3.1 Move the `unittest.main()` guard in `tests/contract/test_cli.py` to the end of the file.
      Done when the file ends with the guard and all its tests still run.
- [x] 3.2 Run the format, lint, schema, documentation, topology and test checks. Done when all
      pass.
