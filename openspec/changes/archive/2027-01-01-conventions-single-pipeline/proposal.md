# Proposal

## Why

`docs/reference/conventions.md` says in its Formatters section that "the two generated pipeline
files" belong to the CUE projection and that the projection check "regenerates the pipeline
files". Change `remove-gitlab-delivery-plane` (2026-12-22, DR-0005) deleted `.gitlab-ci.yml` and
its projection entry, so `.config/checks/ci-projection/policy.toml` declares one projection,
`.github/workflows/verify.yml`; the page still counts two generated pipeline files.

## What Changes

- The Formatters paragraph of `docs/reference/conventions.md` names the one generated GitHub
  pipeline file instead of "the two generated pipeline files".
- `CONTRIBUTING.md` names the one GitHub pipeline and its projection policy source instead of
  "the Forge pipelines" and `.config/ci/verification.toml` alone.

Not changed: the formatter options, the CI projection policy, the workflow, the OpenSpec
configuration and specifications, and captured records that name the removed GitLab plane.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`docs/reference/conventions.md`, `CONTRIBUTING.md`.
