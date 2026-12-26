# Tasks

## 1. Declarations and admission authority

- [x] 1.1 Add `src/web_ingestion/declarations.py` and derive `contracts.py`, `policy.py` constants
      from `ingestion-policy.json` and `routing.json`; record `policy_version` and
      `workload_id`. Done when no runtime module repeats a policy literal and the unit tests pass.
- [x] 1.2 Make `ingest` admit only requests matching an authorized workload, with a refusal for
      an unlisted request. Done when a contract test shows an unlisted request is refused with
      `workload_not_authorized` and a listed one records its `workload_id`.
- [x] 1.3 Update `ingestion-policy.json`: user agent `WebIngestGate/1.0`, media types
      `text/html`, `text/plain`, `text/markdown` (no PDF), and the validators/docs that name them.
      Done when `validate_schemas.py` and the affected tests pass.

## 2. Real decisions and refusal receipts

- [x] 2.1 Evaluate robots.txt before the page fetch and record the real robots decision, reason,
      digest and crawl delay. Done when a contract test shows that a robots-disallowed request
      never fetches the page and its robots decision/reason/digest come from the robots evaluation.
- [x] 2.2 Add `refusal-receipt.schema.json` and `StageStore.record_refusal`; every admission
      refusal writes a body-redacted refusal receipt. Done when each refusal stage has a test that
      reads its refusal receipt and the schema validator accepts it.
- [x] 2.3 Generate a fresh `request_id` per execution. Done when two identical requests get
      different ids and the duplicate content is still staged as `duplicate`.

## 3. Per-page crawl admission

- [x] 3.1 Return every extracted page from the Firecrawl adapter and admit each page on its own
      URL and robots decision; stage one receipt per admitted page and a refusal per denied page.
      Done when a contract test with three pages (two admitted, one denied) shows two receipts,
      one refusal and no content from the denied page.
- [x] 3.2 Update `runtime.py`, `validation.py`, `cli.py` and the tests that read the handler
      result or the receipt fields. Done when the full test suite passes.

## 4. Receipt authenticity

- [x] 4.1 Add `integrity.py`: per-stage-root Ed25519 key, canonical signing bytes, sign and
      verify; `StageStore.stage`/`promote` sign and verify; the receipt schemas require
      `issuer_key_id` and `signature`.
- [x] 4.2 Add `web-ingest verify-receipt`; `promote` refuses a receipt whose signature or
      admission fields do not verify. Done when tests show a tampered receipt fails verification
      and a valid one verifies offline from its public key.

## 5. Dependencies, documentation and verification

- [x] 5.1 Move `crawl4ai`, `crawlee[playwright]` and `scrapy` to the `benchmark` dependency group
      and add `cryptography` to runtime dependencies; refresh `uv.lock`. Done when the runtime
      environment imports without them and the benchmark test still resolves them.
- [x] 5.2 Update `docs/reference/contracts.md`, `docs/reference/cli.md`, `docs/reference/admission.md`
      and `CHANGELOG.md` to state the implemented contract; add DR-0007 recording the enforcement
      decisions. Done when `check_documentation.py` passes.
- [x] 5.3 Run every command of the `check` task on the lane head. Done when each exits 0.
