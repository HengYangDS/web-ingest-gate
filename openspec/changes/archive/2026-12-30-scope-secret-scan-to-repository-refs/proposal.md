# Proposal

## Why

The `web-ingest-gate-security` proof gate runs `gitleaks git --no-banner --redact=100
--exit-code 1 .`, and gitleaks' default log options scan every ref. One of them is ETHOS's
tool-state ref `refs/ethos/attestations-set`, whose single synthetic commit records effect
attestations. An attestation payload pairs a ref name with its commit id, so a branch named
`work/20261230-match-robots-product-token` produces the text
`match-robots-product-token":"<40 hex>`, which gitleaks' `generic-api-key` rule reads as a key and
a secret. On 2026-12-30 the gate reported such findings in `evidence/attestations/<sha>.json` files and
blocked the proof of a change that adds no credential; every branch and tag is clean.

## What Changes

- The gate's command and the `mise run check` command pass
  `--log-opts "--full-history --exclude=refs/ethos/attestations-set --all"`, so the scan covers
  every ref reachable commit except those of ETHOS's `refs/ethos/attestations-set`, including
  branches, tags and remote-tracking refs. Every rule, `--redact` and exit code stay.
- `CHANGELOG.md` `[Unreleased]` records the scan scope and what it excludes.

Not changed: the rules gitleaks applies, the redaction, the gate's dimensions and evidence class,
and the other proof gates.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. `skip_specs: true` applies.

## Impact

`.ethos/profile.toml`, `.config/mise/config.toml`, `CHANGELOG.md`.
