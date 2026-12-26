# Tasks

## 1. Admission declaration

- [x] 1.1 Add the `recruitment-spark-releases` workload entry to
      `system/policies/authorized-workloads.json` with the proposal's URL, purpose, mode,
      `max_pages` and `timeout_seconds`. Done when `validate_schemas.py` accepts the declaration.
- [x] 1.2 State in `docs/reference/runtime-validation.md` that runtime validation runs the three
      reviewed workloads and that the declaration may list other admitted workloads. Done when the
      documentation format checks pass.
- [x] 1.3 Add the changelog entry under `[Unreleased]`. Done when the changelog reads correctly
      against the change.

## 2. Reviewed-set boundary

- [x] 2.1 Change `validation.load_workloads` to require the three reviewed ids are present and to
      return only those entries. Done when `web-ingest validate-workloads` still runs the three
      reviewed workloads and a missing reviewed workload raises `drifted`.
- [x] 2.2 Add a unit test that an extra authorized workload stays out of the reviewed set. Done
      when the test fails on the old equality check and passes on the new one.

## 3. Verification

- [x] 3.1 Run the repository test suite and schema validation. Done when both pass.
- [ ] 3.2 Obtain the full ETHOS proof on the archived head. Done when the proof verdict is pass.
