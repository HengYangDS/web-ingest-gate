# Design

## Context

See [proposal.md](proposal.md). Receipts are signed with Ed25519 over canonical JSON of the record
(`integrity.py`); robots.txt is evaluated before each page fetch with `urllib.robotparser`, which
ignores the `Content-Signal` directive. `tool-survey` for DSSE mapping and Content-Signal parsing
found no installed tool or skill that covers either; the DSSE pre-authentication encoding and the
Content-Signal directive are small and specified, and `cryptography` is already a runtime
dependency, so both are implemented without a new dependency.

## Goals / Non-Goals

**Goals:**

- One evaluated value per decision: `Content-Signal` is read once with robots.txt and its value and
  admission decision are recorded in the receipt.
- A standard attestation derived on demand from a receipt, not stored beside it as a second
  authority.
- A receiver can verify the envelope, the statement, the subject digest and the embedded receipt
  offline with one public key.

**Non-Goals:**

- Anchoring to a timestamp authority or transparency log, key distribution, or a Fulcio/Rekor
  certificate; DR-0007 keeps those out until a consumer asks.
- Changing the canonical receipt format or adding a second signature scheme.
- Enforcing Content-Signal for crawlers other than this gate's user agent.

## Decisions

1. **Content-Signal is part of the robots evaluation.** `ingestion-policy.json` gains
   `robots.content_signal` with `signal` (currently `ai-input`) and `respect_no` (currently
   `true`). `declarations.content_signal()` reads it. `policy.evaluate_robots` keeps its RFC 9309
   result in `RobotsDecision` and adds the content-signal value for the configured signal
   (`yes`, `no` or `unspecified`) and `content_signal_allowed`. A signal not mentioned in the
   selected group is `unspecified` and allows; with `respect_no` true a `no` disallows.
2. **The parser follows the Content Signals Policy group rules.** Lines are grouped by
   `User-agent`, comments start at `#`, directive and signal names are case-insensitive. A group
   whose user-agent value is a case-insensitive substring of the gate's agent string takes
   precedence over `*` groups; when no specific group matches, `*` groups apply. Within the
   selected groups `Content-Signal:` holds comma-separated `name=value` pairs with values `yes`
   or `no`; unknown names and values are ignored, and the last occurrence of a name wins.
3. **A refused signal is its own refusal stage.** The controller refuses with `content_signal`
   (preflight, before the page fetch) or `page_content_signal` (crawl page, before staging and
   after the adapter returned the page), with reason
   `content_signal_disallow:<signal>`; the refusal schema's stage enum gains both. The staged
   receipt records `content_signal: {signal, value, decision}`; `robots_decision` stays the
   robots.txt result. `crawl_delay_seconds` and `robots_sha256` keep covering the same robots.txt
   bytes, so the digest still pins the signal text.
4. **The attestation is derived, not stored.** `attestation.py` builds the in-toto Statement v1
   (`_type: https://in-toto.io/Statement/v1`, one subject named by `final_url` with
   `digest: {sha256: content_sha256}`, `predicateType:
https://github.com/HengYangDS/web-ingest-gate/attestation/receipt/v1`, and the complete signed
   receipt as `predicate`). The DSSE envelope uses `payloadType: application/vnd.in-toto+json`,
   base64 payload of the canonical statement JSON and one signature over the DSSE PAE
   (`DSSEv1 <len(type)> <type> <len(body)> <body>`) with `keyid` equal to `issuer_key_id`.
   `web-ingest attest-receipt --stage-root --receipt --out` verifies the receipt with the issuer
   public key before writing the envelope; `web-ingest verify-attestation --attestation
--public-key` checks the PAE signature, the statement type, the subject digest against
   `predicate.content_sha256` and the embedded receipt signature.

## Risks / Trade-offs

- [A receipt staged under the old declaration] → it carries the old `policy_version` and promotion
  refuses it; the old declaration is superseded in place and the digest is the record of which
  policy decided.
- [A site's `Content-Signal` is a preference, not enforcement] → the gate treats it as declared
  policy input with `respect_no: true`; an operator who disagrees changes the declaration, which
  changes `policy_version`.

## Migration

No stored receipt is rewritten. `attest-receipt` derives an envelope from any valid receipt,
including one staged before this Change; `verify-attestation` requires no state.
