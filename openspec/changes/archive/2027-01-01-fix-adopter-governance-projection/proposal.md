# Proposal

## Why

`docs/guides/adopter-governance.md` tells a contributor, before apply, to run "the Python and
GitHub projection dry-runs against the exact branch HEAD". The installed ETHOS 0.3.0-beta.3 offers
no such commands: `ethos --help` lists adopt, attestation, host, land, mcp, plan, prove,
publish and status, and `ethos lane --help` lists lane operations. `ethos lane project`
generates every declared native projection, this
repository declares only the GitHub pipeline in `.config/checks/ci-projection/policy.toml`, and its
preview (or `--check`) is the dry run. `ethos plan --root` compiles the plan for the branch HEAD.

## What Changes

- Replace that sentence with the commands the installed product offers: preview the plan with
  `ethos plan --root <repository-root>` and check the generated GitHub pipeline with
  `ethos lane project --check --root <repository-root>`.

Not changed: the rest of the paragraph or the delivery-train section.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`docs/guides/adopter-governance.md`.
