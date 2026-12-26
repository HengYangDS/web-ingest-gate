# Design

## Context

See [proposal.md](proposal.md). DR-0006's narrower position and the 2026-12-26 expert committee
report name the same gaps: constants in receipts, the allowlist unused on `ingest`, policy
declarations unused at runtime, first-page-only crawl admission, unsigned receipts and a
field-only `promote`. This Change makes each declared contract true and leaves no behavior claim
unbacked by code.

## Goals / Non-Goals

**Goals:**

- One authority for each fact: `authorized-workloads.json` for which requests may be ingested,
  `ingestion-policy.json` for network, media and agent policy, `routing.json` for modes, routes and
  page limits, the stage-root issuer key for receipt authenticity, and the repository schemas for
  the persisted shape.
- A receipt that records the decisions actually taken, including refusals as negative evidence.
- Crawl admission that holds page by page.
- Receipts a third party can verify offline without trusting the producing process.
- Runtime dependencies limited to what the runtime imports.

**Non-Goals:**

- Onboarding a named consumer in this Change; it is the next step and lives in the consumer's own
  repository.
- Externally anchored timestamps, transparency logs or key distribution; the issuer key is per
  stage root and the public key is exported beside it. Those are a later Change if a consumer needs
  them.
- Changing the Firecrawl loopback runtime, the promotion confirmation, the bridge or the recorded
  evidence and benchmark history.
- Legal or regulatory claims.

## Decisions

1. **Allowlist matching is exact on the declared request identity.** A request matches an
   authorized workload when `canonicalize_url(url)` equals the entry's URL, `purpose` and `mode`
   are equal, `max_pages` is equal and `timeout_seconds` is at most the entry's bound. The allowlist
   is read on every admission; `IngestionController` accepts an injected workload mapping so unit
   and contract tests supply fixtures without touching the tracked file. `request_id` is 24 hex
   characters from `secrets.token_hex(12)`, fresh for each execution.
2. **Runtime declarations are loaded through one module.** `declarations.py` reads the three
   tracked JSON files, exposes typed accessors and computes `policy_version` as the SHA-256 of the
   canonical JSON of the three documents. `contracts.py`, `policy.py` and `controller.py` derive
   their constants from it; no duplicate literal remains. Tests stub the declaration files through
   the module's path parameters.
3. **Robots before the page.** `preflight` fetches and evaluates robots.txt first, records the
   decision, reason, robots digest and crawl delay, then fetches the page and checks its media
   type. `RobotsDecision` gains `source_digest`; the robots text digest is the SHA-256 of the
   fetched bytes (the empty file's digest when `robots.txt` is absent). `crawl_delay_seconds` stays
   recorded even though the client does not wait.
4. **Refusals leave a receipt.** `StageStore.record_refusal` writes a signed, schema-validated
   `refusal-receipt` under `<stage-root>/refusals/` with the stage, reason, purpose, mode, the
   SHA-256 of the requested URL and, for a page refusal, of the page URL, the workload id if known,
   and the URL itself only when that target passed public-target validation. Credentials and
   private targets therefore never appear in a refusal receipt. The controller calls it before
   raising the existing `IngestionError` on every refusal path, including a missing browser handler
   (`handler`) and a crawl that admits no page (`page`). Refusal receipts are body-redacted and
   never promotable.
5. **Per-page crawl.** `ExtractedPage` replaces the tuple handler result; `FirecrawlClient.crawl`
   returns every page up to the limit and `scrape` returns a one-page list. The controller validates
   each page's URL and robots decision, stages one receipt per admitted page with `page_index` and
   `pages_discovered`, records a refusal for each denied page, and refuses with
   `no_page_admitted` when none is admitted. `content_type` of an extracted page is `text/markdown`.
   `IngestionOutcome.stage_receipts` lists the receipts; `stage_receipt` stays for the single-receipt
   case.
6. **Receipt authenticity.** `integrity.py` owns Ed25519 key creation, canonical signing bytes,
   signing and verification. The canonical bytes are the JSON of the record without `signature`
   (`sort_keys`, compact separators, UTF-8). `StageStore.stage` signs; `promote` verifies the
   staged signature and the admission fields, then re-signs the promoted record; `verify-receipt`
   checks a receipt against a public key file. `cryptography` becomes a runtime dependency and
   moves out of the dev group.
7. **Benchmark libraries leave runtime dependencies.** `crawl4ai`, `crawlee[playwright]` and
   `scrapy` move to `[dependency-groups] benchmark`, which the benchmark tool and its test use;
   `uv.lock` is refreshed with the locked toolchain.

## Risks / Trade-offs

- [An existing caller that sends a request not in the allowlist] → it was never authorized by this
  repository's boundary; the refusal names the missing authorization and the fix names the
  admission packet.
- [The stage root holds a private key] → the key lives only under the caller-owned stage root,
  is created with mode 0600 and is not tracked; losing the key invalidates verification of old
  receipts, which is recorded in the reference doc.
- [Per-page crawl changes the handler contract and the CLI output] → both are internal to this
  repository; the staged and promoted receipt schemas gain the new fields and keep
  `x-forbidden-recursive-keys`.
- [Larger Change] → one commit per group of tasks; the check and the review run on each step.

## Migration Plan

No persisted production data exists outside the ignored `evidence/` and `build/` trees. Existing
staged receipts under local stage roots are test residue and are not migrated; a stage root with
old receipts still verifies them only with its own issuer key, which old receipts lack, so
`promote` refuses them as unsigned — re-ingest instead. Roll back by reverting the commits; the
schemas return to the previous shape.
