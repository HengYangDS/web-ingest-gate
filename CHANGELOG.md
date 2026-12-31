# Changelog

All notable changes to Web Ingest Gate are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- The TDM Reservation Protocol is a policy input: `ingestion-policy.json` declares
  `tdm.respect_reservation`, the gate fetches the origin's `/.well-known/tdmrep.json`, applies the
  matching `location` rule and then the response `tdm-reservation` header and HTML meta in the
  protocol's order, refuses a reservation of `1` under `tdm` or `page_tdm`, and records
  `tdm_reservation` and `tdm_sha256` on every staged and promotion receipt. DR-0010 records the
  decision.
- A static-route staging and promotion receipt records `raw_body_sha256`, the SHA-256 of the raw
  HTTP response body bytes the static extractor read, beside the extracted-content
  `content_sha256`. Browser and crawl receipts omit the field because their content comes from
  the Firecrawl adapter's text, not from those raw bytes.
- `web-ingest attest-receipt` maps a signed receipt to an in-toto Statement v1 in a DSSE envelope
  signed over the DSSE pre-authentication encoding, and `web-ingest verify-attestation` verifies
  the envelope, subject digest and embedded receipt offline. The canonical receipt stays the stored
  record; the envelope is derived on demand.
- `Content-Signal` is a policy input: `ingestion-policy.json` declares the signal (`ai-input`) and
  that a `no` refuses (`respect_no`), robots evaluation reads the directive with robots.txt group
  precedence, a `no` writes a refusal receipt under `content_signal` or `page_content_signal`, and
  staged and promotion receipts record the `content_signal` value and decision. DR-0009 records the
  decision and its relation to DR-0008.
- Authorized workload `recruitment-spark-releases` (`https://spark.apache.org/releases/`, static
  mode, one page, 45 s) for the data-department-recruitment consumer pilot. The
  `web-ingest validate-workloads` command requires the three reviewed workloads to be present in
  the declaration and runs only those three.
- Receipt authenticity: each stage root owns an Ed25519 issuer key
  (`<stage-root>/issuer/ed25519.key`, public key beside it); staged, promoted and refusal receipts
  carry `issuer_key_id` and `signature`, and `web-ingest verify-receipt` verifies a receipt offline
  against a public key file. `promote` refuses an unsigned, tampered or wrong-policy-version
  receipt and re-signs the promoted record.
- Body-redacted refusal receipts under `<stage-root>/refusals/` for every admission refusal, with a
  new `refusal-receipt` schema; the refusal carries its stage, reason, workload id when known and
  page URL when known.

### Changed

- `web-ingest verify-receipt` reports `receipt_kind` (`staged`, `promoted` or `refusal`) in place
  of `promotion_state`, and refuses a signed document that is none of the three receipt kinds with
  `receipt_kind_unknown`.
- The secret scan covers every commit reachable from any ref except ETHOS's tool-state ref:
  `gitleaks` receives `--log-opts "--full-history --exclude=refs/ethos/attestations-set --all"`
  in the proof gate and in `mise run check`. Branches, tags and remote-tracking refs are scanned
  as before;
  `refs/ethos/attestations-set` is not, so a ref name paired with its commit id there no longer
  trips the `generic-api-key` rule. The rules, redaction and exit code are unchanged.
- The Firecrawl crawl job for a crawl request now receives the admitted robots decision's
  positive crawl delay as the top-level `delay` in seconds between scrapes when
  `robots.respect_crawl_delay` is true; a browser request and a declaration that does not
  respect crawl delay send no `delay`.
- The Firecrawl topology startup time now counts against the request timeout budget: the adapter
  call for a browser or crawl request receives the time left after the preflight fetch sequence
  and the topology startup, and a topology whose startup uses the remaining budget is removed
  and the request refuses under `handler` with reason `request_timeout`.
- `--stage-root`, `--bridge-root` and `--evidence` must be absolute paths as the CLI reference
  declares; a relative path is now a usage error that exits with status 2 before the command
  runs.
- The request timeout is one deadline for the preflight fetch sequence: the robots.txt and TDM
  file fetches, the crawl-delay checks and waits, the page fetch with its redirects and the
  final-origin TDM file fetch all use the time left in `timeout_seconds` from the start of the
  preflight fetch sequence; a crawl delay that no longer fits the budget left after the TDM
  file fetch refuses under `robots` with reason `crawl_delay_exceeds_timeout` before sleeping.
  Previously each
  fetch and check received its own budget derived from the full timeout. The page-level robots
  and TDM checks of each browser or crawl page also share one `timeout_seconds` deadline per
  page, measured from the start of that page's checks.
- The Firecrawl adapter call for a browser or crawl request receives the time left in
  `timeout_seconds` after the preflight fetch sequence instead of a fresh full timeout; when no
  time remains the request refuses under `handler` with reason `request_timeout` before the
  topology starts.
- The declared crawl delay of a cached redirect destination is waited before every request to
  it (including a redirect back to the requested URL or an earlier hop), not only when the
  destination is first evaluated; when that cached delay leaves no room in the remaining
  request timeout the gate refuses under `hop_robots` with reason
  `crawl_delay_exceeds_timeout` before the request.
- A `Crawl-delay` value with fractional decimal seconds (for example `0.5`) is now parsed and
  honored; previously `urllib.robotparser` returned no delay for it. The value is read from the
  robots.txt group that applies to the gate's user agent (matched on the product token before
  `/`, specific groups before `*`) and must be ASCII digits with an optional decimal fraction;
  a malformed, signed, negative or non-finite value is ignored.
- A redirect destination's `robots.respect_crawl_delay` wait is applied before the destination
  request: when the destination's robots decision reports a positive crawl delay, the gate waits
  that delay within the remaining request timeout after the destination's robots fetch, before
  requesting the destination; a delay that leaves no room in that budget refuses under
  `hop_robots` with reason `crawl_delay_exceeds_timeout`.
- `robots.respect_crawl_delay` is enforced: when it is true and the robots decision reports a
  crawl delay, the gate waits that delay before the page request and gives the page fetch the
  remaining request timeout; a delay that leaves no room within the request timeout refuses
  under `robots` with reason `crawl_delay_exceeds_timeout` before the TDM file fetch.
  Previously the declared flag and the parsed delay were recorded but never applied.
- A robots.txt fetch follows the RFC 9309 access results: a 4xx status is an unavailable file
  and the gate evaluates empty rules (access allowed), as it did for 404; a 5xx status is
  unreachable and the gate assumes complete disallow, refusing with reason
  `robots_unreachable:http_status:<code>` instead of `robots_unavailable:...`. The robots.txt
  read budget rises from 256 KiB to 512 KiB, above the RFC 9309 parsing limit.
- Robots.txt and `Content-Signal` are evaluated for every redirect destination after target
  validation and before the destination request, so an intermediate or final destination whose
  robots refuses it is never requested; a refusal is recorded under `hop_robots` or
  `hop_content_signal` with the destination as `page_url`, and the admitted receipt records the
  final destination's robots decision. Previously the final destination's body was fetched
  before its robots decision and intermediate destinations were not checked at all; refusal
  receipts written before this change keep the `final_robots` and `final_content_signal` stage
  names.
- A browser or crawl adapter handler failure (`OSError`, `AdapterError` from the Firecrawl
  adapter, or a JSON/UTF-8 decoding error) is a refusal under `handler` with reason
  `handler_error:<ExceptionType>` and a refusal receipt; previously the exception escaped the
  controller with no refusal receipt. Other exceptions propagate unchanged.
- A URL that cannot be parsed (malformed port or bracketed host), or a redirect `Location` that
  cannot be parsed, is refused with reason `invalid_url` and a refusal receipt under `target` or
  the fetching stage; previously a `ValueError` escaped and left no refusal receipt.
- Bridge preparation and in-memory delivery verify the promoted receipt against a caller-supplied
  public key (`prepare-rag --public-key PUBLIC_KEY_PEM`); previously a hand-written JSON with
  `promotion_state: promoted` was accepted, and runtime validation now passes the stage root's
  issuer public key.
- Response header names are read case-insensitively for redirect `Location`, the `Content-Type`
  media-type check, the static receipt's `content_type` and the TDM HTML meta check; a server
  sending `location:` or `content-type:` in lower case is no longer refused or ignored.
- A network or transport failure during the robots, TDM or page fetch is a refusal under
  `robots`, `tdm` or `transport` with reason `network_error:<ExceptionType>` (wrapped as
  `robots_unavailable:...` or `tdm_unavailable:...`); previously a bare `OSError` escaped and
  left no refusal receipt.
- DR-0008 records the consumer-conditional status of the repository: it stays active and is
  reviewed on 2027-03-26 against the named-consumer condition, with no scheduled task.
- The ETHOS pin moves to 0.3.0-beta.3 (`rebind-ethos-0-3-0-beta-3`), bringing the change-scope
  gate fix, the rebuilt-tag publication fix and the rule-derived selection reasons; the runtime
  rebinds to 0.3.0-beta.3.
- Admission decisions in receipts are real: `ingest` matches the request against
  `system/policies/authorized-workloads.json` and records `workload_id`; `ingestion-policy.json`
  and `routing.json` are read at runtime and receipts record `policy_version`; robots.txt is
  fetched and evaluated before the page request and the receipt records `robots_decision`,
  `robots_reason`, `robots_sha256` and `crawl_delay_seconds`; `policy_decision` and
  `policy_reason` record the admission taken, not constants. The user agent becomes
  `WebIngestGate/1.0`; `application/pdf` is no longer an allowed media type and `text/markdown`
  names adapter-extracted pages.
- Crawl admits every extracted page: each page is validated for target and robots on its own URL,
  staged as its own receipt with `page_index` and `pages_discovered`, or refused with a refusal
  receipt. `request_id` is fresh per execution; duplicate content is still detected by
  `content_sha256`.
- `crawl4ai`, `crawlee[playwright]` and `scrapy` move from runtime dependencies to the `benchmark`
  dependency group; `cryptography` is a runtime dependency. `mise run bootstrap`, `mise run check`,
  the `web-ingest-gate-tests` proof gate and the README, AGENTS.md and first-run test commands
  install the `benchmark` group. New runtime-validation evidence carries the schema id
  `web-ingest-gate-runtime-validation-v3` and digests `ingestion-policy.json` and `routing.json`
  as well.
- The repository runs ETHOS 0.3.0-beta.1: `.config/mise/config.toml` declares it in place of
  0.2.0, and native `mise lock` holds it. `openspec/config.yaml` gains the paradigm's shared
  design rule on derived measures and protected outcomes. `uv.lock` moves crawl4ai to 0.9.7,
  rpds-py to v2026.12.2 and tokenizers to v1.0.1. No requirement of a specification changes
  (`skip_specs`).
- The repository is renamed from Controlled Web Ingestion to **Web Ingest Gate** (`web-ingest-gate`) and
  states its narrower position in DR-0006: it is the admission gate and redacted-evidence contract for
  web ingestion, and acquisition and extraction belong to replaceable adapters. The canonical name moves
  in `pyproject.toml`, `uv.lock`, `.ethos/profile.toml` (`profile_id` and gate ids), documentation
  subjects, schema titles and module docstrings, and new runtime-validation evidence carries the schema
  id `web-ingest-gate-runtime-validation-v2`; evidence already recorded keeps its id. The policy's
  `scope` string names the narrower position, and DR-0004 gains the superseded status DR-0003
  carries. No behavior, import package, CLI or policy schema id changes.
- `requires-python` now reads `>=3.14,<3.15`, the owner's bound of 2026-12-25. The 3.14 floor
  stays; `uv.lock` re-resolves to `==3.14.*`, dropping the Python 3.15 resolution markers and the
  cp315 wheels except the twelve abi3-tagged `cryptography` ones, and `AGENTS.md` states the bound.
  A consumer on Python 3.15 or newer can no longer install the package; no package version changes.
- The supply takes the newest stable releases older than 24 hours: `uv.lock` moves chardet 7.8.0,
  httpcore2 2.18.2, httpx2 2.18.2 and regex 2026.12.23, and the GitHub Actions job installs mise
  2026.12.16. No product behavior changes.
- The supply takes the newest stable releases older than 24 hours: `uv.lock` moves `openai` 3.76.1. No
  product behavior changes.
- The disposable Firecrawl topology runs Redis 8.12.2, a security release, and RabbitMQ 4.4.2, each pinned
  by its index digest; the runtime acceptance passed on them. No command, workload or limit changes.
- The supply takes the newest stable releases older than 24 hours: `uv.lock` moves crawlee 1.11.9,
  hyperframe 6.2.1, pygments 2.21.1, soupsieve 4.1.6 and trimesh 5.2.6, and the GitHub Actions job
  installs mise 2026.12.15. No product behavior changes.
- The repository runs ETHOS 0.2.0, the stable release published on 2026-12-23:
  `.config/mise/config.toml` pins `github:HengYangDS/ethos` 0.2.0 and `mise.lock` carries its three
  platform rows with `provenance = "github-attestations"`. The shipped verification model equals
  0.2.0-beta.18's, so `.github/workflows/verify.yml` is unchanged. No product behavior changes.
- GitHub is the repository's sole hosted delivery plane: `.ethos/release.toml` declares only the
  GitHub publication peer, and the GitLab CI projection `.gitlab-ci.yml` with its parameters,
  runner entry and projection-policy entry is removed after the GitLab project was deleted. A new
  decision record DR-0005 supersedes DR-0003 and updates DR-0001 and DR-0002 in part; current
  documentation and contract tests describe GitHub alone. The GitHub Actions workflow is
  unchanged and no product behavior changes.
- The repository runs ETHOS 0.2.0-beta.18, the newest published release and the first whose
  profile accepts the Screen Surface `[screen]` declaration: `.config/mise/config.toml` pins
  `github:HengYangDS/ethos` 0.2.0-beta.18 and `mise.lock` carries its three platform rows with
  `provenance = "github-attestations"`. `.ethos/profile.toml` declares
  `[screen] modules = ["src/web_ingestion/presentation.py"]`, the one authored module that writes
  the screen streams. The shipped verification model equals beta.17's, so the generated Forge
  pipelines are unchanged. No product behavior changes.
- The unused `cue` tool pin is removed from `.config/mise/config.toml` and its lock entry from
  `.config/mise/mise.lock`; `ethos lane project` compiles `.config/ci/pipeline.cue` with the CUE
  bundled in ETHOS. No product behavior changes.
- The repository runs ETHOS 0.2.0-beta.17, the newest published release: `.config/mise/config.toml`
  pins `github:HengYangDS/ethos` 0.2.0-beta.17 and `mise.lock` carries its three platform rows with
  `provenance = "github-attestations"`. `ethos lane project` regenerated `.github/workflows/verify.yml`
  from the model beta.17 ships, which uploads the verification report when the run is not cancelled
  and the report exists; `.gitlab-ci.yml` is unchanged. No product behavior changes.
- Both Forge pipelines are generated by `ethos lane project` from the verification model ETHOS
  ships: `.config/ci/verification.toml` sets the parameters, `.config/ci/pipeline.cue` instantiates
  it, and each hosted job installs the locked toolchain with mise and runs
  `ethos prove --host --execute --full --json`, keeping the report as an artifact. `tools/ci/project.py`
  and its test are removed, the projection gate and `mise run check` run
  `ethos lane project --check`, and `mise run fix` keeps only the formatter.
- Canonical documents name `state: canonical` and drop the departed `canonical_for` relation;
  `docs/decisions/` holds only the records and a README table of them, each record carries its
  date, and the staging and promotion tests assert the complete accepted receipt keys instead of
  denying individual names. No product behavior changes.
- `web-ingest`, the CI checks and the benchmark runner render their results through
  `web_ingestion.presentation`: one JSON document with `schema_version` and `ok` off a terminal or
  with `--json` on the `web-ingest` subcommands, a human frame on a terminal, and a `problem` of
  title, evidence, impact and fix on refusal; a `web-ingest` refusal now exits with status 1
  instead of raising. Diagnostics go to stderr through the `web_ingestion` logger, as a human
  line on a terminal and one JSON object per line otherwise, with `LOG_FORMAT` overriding the
  stream.
- The repository declares the ETHOS release that governs it: `.config/mise/config.toml`
  pins `github:HengYangDS/ethos` 0.2.0-beta.14 with `locked_verify_provenance` on, in
  place of the `http:ethos` table that adoption now reports as a conflict; an install
  checks each archive against its GitHub artifact attestation as well as its published
  digest, and the lock records `provenance = "github-attestations"` for all three
  platforms. `.ethos/profile.toml` lists that path and this file among the paths a
  Change may touch. No product behavior changes.
- Formatting has one owner, ETHOS's format ownership: `mise run check` runs
  `ethos lane format --check` and `mise run fix` runs `ethos lane format --apply` in place of
  their Prettier, Taplo and Ruff steps, and the proof drops its three repository format gates
  for ETHOS's `source-format`. Mise no longer installs `node`, `npm:prettier`, `ruff` or
  `taplo`, and `.config/checks/prettier/prettierignore` is removed; `.gitattributes` is now the
  one list of the vendored roots. OpenSpec's configuration, its specifications and the active
  Changes are no longer rewritten by a formatter, so no format check covers them; OpenSpec
  validation judges structure, not layout. No product behavior changes.
- The supply moves to the newest stable releases older than 24 hours, ending the freeze of 14
  November: the Python lock updates 34 packages and drops four that upstream no longer needs
  (`courlan` 1.5.0 drops `babel` and `tld`; `trafilatura` 2.4.0 drops `justext`, which brought
  `lxml-html-clean`); Mise moves `cue` 0.18.0 and uv 0.13.13; the GitLab job images move to
  uv 0.13.13 by digest and `astral-sh/setup-uv` to v10.4.2 by commit. Python stays at 3.14.10.
- The supply moves again to the newest stable releases older than 24 hours: the Python lock
  updates 20 packages, `tokenizers` 0.23.3 → 1.0.0 the one major update, and drops none; Mise
  moves `cue` 0.18.1, Python 3.14.11 and uv 0.14.0; the GitLab job image moves to uv 0.14.0 by
  digest. Gitleaks stays at 8.30.1 and ETHOS at 0.2.0-beta.14.
- The Python lock resolves for macOS and Linux only, so it no longer carries Windows wheels or
  packages that neither system installs. No package version changed.
- The Mise lock's Python moves from python-build-standalone build 20261026 to 20261201, still
  CPython 3.14.10, on its three platforms, each checksum equal to the release's published digest.
- The Python floor rises to 3.14: `requires-python` reads `>=3.14`, the GitHub matrix and the
  GitLab pipelines run 3.14 alone, and `backports-zstd` leaves the lock because the 3.14 standard
  library supplies zstd. A consumer on 3.12 or 3.13 can no longer install wib.

### Fixed

- The robots.txt group for the gate is now chosen by an exact, case-insensitive match of a
  `user-agent` value against the product token `WebIngestGate` before `/` in the declared user
  agent, for allow/disallow, `Crawl-delay` and `Content-Signal`. A value that is only a substring
  of the token (for example `User-agent: web`) no longer applies, a group naming the full
  user agent with its version (`User-agent: WebIngestGate/1.0`) no longer decides allow/disallow,
  an empty `user-agent` value applies to none, and groups naming the token apply together.

## [0.1.0] - 2026-11-12

### Added

- The `web-ingest` command line, the repository's single entry point. `ingest` admits, collects and
  stages one request; `promote` explicitly promotes one staging receipt; `prepare-rag` prepares a
  body-redacted bridge manifest without delivering content to a sink; `validate-workloads` runs the
  reviewed workload set and writes one body-redacted evidence record.
- Policy-bound admission of explicitly authorized public web sources, acquisition through a
  replaceable adapter, and receipts that keep raw bodies, credentials and private targets out of
  tracked records.
- The repository checks, run locally with `mise run check` and in both Forges' pipelines: tests,
  schema and declaration evidence, documentation, source topology, the CI projection, formatting
  and secret scanning.
- `VERSION` as the only version source, and the MIT License.

[Unreleased]: https://github.com/HengYangDS/web-ingest-gate/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/HengYangDS/web-ingest-gate/releases/tag/v0.1.0
