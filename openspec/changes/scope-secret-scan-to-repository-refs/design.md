# Design

## Context

`gitleaks git` defaults to `--full-history --all`: it scans the history of every ref. The
repository's only non-branch refs are ETHOS's `refs/ethos/attestations-set`, a synthetic commit
(`ETHOS Attestation Set`, epoch date) whose tree holds one JSON file per effect under
`evidence/attestations/`. That path exists in no branch. A payload records
`{"refs/heads/work/20261230-match-robots-product-token": "<commit id>"}`; the keyword the rule
keys on is the change name's word `token`, and the value is a 40-character hexadecimal commit id,
which the rule's entropy check accepts as a secret.

## Goals / Non-Goals

Goals: scan the history a person can author or release, every branch and tag, and stop
scanning ETHOS's tool-state refs, without weakening any rule.

Non-Goals: changing gitleaks' rules or version, exempting any path from the rules, changing the
other gates, or changing ETHOS's attestation format.

## Decisions

- Pass `--log-opts "--full-history --branches --tags"` in both the proof gate
  (`.ethos/profile.toml`) and the `mise run check` task (`.config/mise/config.toml`), so the two
  places run the same scan.
- Reject the alternative of a path allowlist for `evidence/attestations/`: a path allowlist would
  also exempt real content committed under that path in a branch, and the file is one line, so a
  line-targeted allowlist would exempt the whole record.
- Reject the alternative of a regex allowlist for `name":"40-hex` pairs: 40 hexadecimal characters
  is the shape of some real tokens, so the rule would stop catching them everywhere.
- A commit reachable only from `refs/ethos/` is not scanned. Its content is generated from the
  commands and digests of ETHOS effects; a credential written there would be an ETHOS defect, not
  repository content.

## Risks / Trade-offs

- A secret committed to a branch and later removed from every reachable branch and tag is not
  scanned once no ref reaches it; the default `--all` scan would not have found it either after
  the ref was deleted, and this changes nothing for that case.
- ETHOS tool-state refs are no longer scanned; if ETHOS ever stores a credential in one, this gate
  will not report it.

## Migration

None.
