# Tasks

## 1. Scope the secret scan to repository refs

- [x] 1.1 Pass `--log-opts "--full-history --branches --tags"` to gitleaks in the proof gate and
      the `mise run check` task. Done when the new command reports no leak and the old one still
      reports the attestation findings.
- [x] 1.2 Record the scope and its exclusion in `CHANGELOG.md`. Done when the entry names what is
      scanned and what is not.
- [x] 1.3 Run the full test suite, the validators and the proof. Done when all pass.
