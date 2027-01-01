---
subject: web-ingest-gate:cli
role: reference
state: canonical
relations: {}
---

# CLI Reference

`web-ingest` is the only user-facing runtime entry point.

```bash
web-ingest ingest --url URL --purpose TEXT --mode static|browser|crawl \
  --max-pages N --timeout-seconds N --stage-root ABSOLUTE_PATH [--json]
web-ingest promote --stage-root ABSOLUTE_PATH --receipt RECEIPT --confirm [--json]
web-ingest prepare-rag --bridge-root ABSOLUTE_PATH --receipt RECEIPT \
  --public-key PUBLIC_KEY_PEM --confirm [--json]
web-ingest validate-workloads --evidence ABSOLUTE_PATH [--json]
web-ingest verify-receipt --receipt RECEIPT --public-key PUBLIC_KEY_PEM [--json]
web-ingest attest-receipt --stage-root ABSOLUTE_PATH --receipt RECEIPT --out ATTESTATION [--json]
web-ingest verify-attestation --attestation ATTESTATION --public-key PUBLIC_KEY_PEM [--json]
```

`--stage-root`, `--bridge-root` and `--evidence` must be absolute paths; a relative path is a
usage error and the command exits with status 2 before running.

Static mode uses the in-memory Trafilatura adapter. Browser and crawl modes preflight before any
container starts, then run one disposable, loopback-only Firecrawl topology under native Compose and
remove it after the request. `prepare-rag` verifies the promoted receipt against `--public-key` and
writes a `sink: null` bridge manifest; it never delivers content to a RAG sink. `validate-workloads`
runs the reviewed workload set described in [Runtime Validation](runtime-validation.md).
`verify-receipt` checks one staged, promoted or refusal receipt against the public key file given by
`--public-key` (a stage root's issuer key is `<stage-root>/issuer/ed25519.pub.pem`), reports its
`receipt_kind` as `staged`, `promoted` or `refusal` and needs no network. `attest-receipt` verifies
the receipt with the stage-root issuer key and writes its in-toto Statement v1 in a DSSE envelope to
`--out`; `verify-attestation` verifies that envelope offline against a public key file. `ingest`
admits only a request that matches an authorized workload; an admitted crawl prints `stage_receipt`
for the first page and `stage_receipts` for all admitted pages, and every refusal is recorded under
`<stage-root>/refusals/`.

## Output

Every command writes one result through `web_ingestion.presentation`. On a terminal it renders a
human frame: the command and its state on the first line, then the labelled fields, then the next
command or the fix. Off a terminal, or when `--json` follows the subcommand, it writes one JSON
object with `schema_version` and `ok` first, then the command's fields, or a `problem` object with
`title`, `evidence`, `impact` and `fix`. A refusal writes the same result and exits with status 1.

The CI checks and the benchmark runner write the same result to standard output and log their
diagnostics to stderr through the `web_ingestion` logger: a human line on a terminal and one JSON
object per line otherwise. `LOG_FORMAT=human` or `LOG_FORMAT=json` overrides the stream.
