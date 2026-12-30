# Design

## Context

`gitleaks git` defaults to `--full-history --all`: it scans the history of every ref. The
repository's refs include branches, tags, remote-tracking refs, a repair ref
(`refs/keep/history-repair/20261014-repair-original`) and ETHOS's
`refs/ethos/attestations-set`, a synthetic commit (`ETHOS Attestation Set`, epoch date) whose
tree holds one JSON file per effect under `evidence/attestations/`. That path exists in no
branch. A payload records `{"refs/heads/work/20261230-match-robots-product-token": "<commit id>"}`;
the keyword the rule keys on is the change name's word `token`, and the value is a 40-character
hexadecimal commit id, which the rule's entropy check accepts as a secret.

## Goals / Non-Goals

Goals: scan the history a person can author or release, on a developer checkout and in the
hosted CI checkout alike, and stop scanning ETHOS's tool-state ref, without weakening any rule.

Non-Goals: changing gitleaks' rules or version, exempting any path from the rules, changing the
other gates, or changing ETHOS's attestation format.

## Decisions

- Pass `--log-opts "--full-history --exclude=refs/ethos/attestations-set --all"` in both the
  proof gate (`.ethos/profile.toml`) and the `mise run check` task
  (`.config/mise/config.toml`), so the two places run the same scan.
- Exclude by ref rather than scope to `--branches --tags`: `--branches` matches `refs/heads/*`
  only, and the hosted verification checks out a detached commit with every branch fetched under
  `refs/remotes/origin/*`, so that scope would scan only tag history there. `--all` keeps the
  default revision set, and `--exclude` before `--all` drops only the attestation ref.
- Passing `--log-opts` also drops gitleaks' default `--diff-filter=tuxdb`, so the scan sees
  deletions and type changes too; that widens the scanned set and hides nothing.
- Reject the alternative of a path allowlist for `evidence/attestations/`: a path allowlist would
  also exempt real content committed under that path in a branch, and the file is one line, so a
  line-targeted allowlist would exempt the whole record.
- Reject the alternative of a regex allowlist for `name":"40-hex` pairs: 40 hexadecimal characters
  is the shape of some real tokens, so the rule would stop catching them everywhere.
- A commit reachable only from `refs/ethos/attestations-set` is not scanned; any other ref,
  including another `refs/ethos/*` ref, is. The attestation set's content is generated from the
  commands and digests of ETHOS effects; a credential written there would be an ETHOS defect, not
  repository content.

## Risks / Trade-offs

- A secret committed to a branch and later removed from every reachable branch and tag is not
  scanned once no ref reaches it; the default `--all` scan would not have found it either after
  the ref was deleted, and this changes nothing for that case.
- `refs/ethos/attestations-set` is no longer scanned; if ETHOS ever stores a credential in it,
  this gate will not report it. A different ETHOS tool-state ref would still be scanned.

## Migration

None.
