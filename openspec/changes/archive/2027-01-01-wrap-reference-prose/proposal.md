# Proposal

## Why

The repository conventions format Markdown at 100 columns with preserved prose wrapping, so a
merged or long line stays as written unless someone wraps it. `docs/reference/cli.md` and
`docs/reference/contracts.md` carry five prose lines longer than 100 columns from earlier edits
(the sixth overlong line in `cli.md` is a fenced usage command, out of scope),
and `tests/contract/test_ci_runtime_bootstrap.py`'s helper docstring still says "the Forge
pipelines" after `remove-gitlab-delivery-plane` left one GitHub pipeline (a nit recorded by the
`conventions-single-pipeline` review).

## What Changes

- Rewrap the over-100-column prose lines in `docs/reference/cli.md` and
  `docs/reference/contracts.md` to 100 columns without changing wording.
- Change the `_verification_parameters` docstring in `tests/contract/test_ci_runtime_bootstrap.py`
  to name the GitHub pipeline.

Not changed: the wording of the reference pages, decision records (including the long superseded
banners), tables (formatted by Prettier), fenced command and diagram blocks, and any code
behavior.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`docs/reference/cli.md`, `docs/reference/contracts.md`,
`tests/contract/test_ci_runtime_bootstrap.py`.
