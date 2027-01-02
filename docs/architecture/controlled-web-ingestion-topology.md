---
subject: web-ingest-gate:topology
role: explanation
state: canonical
relations:
  supersedes: flat benchmark-root organization
  implemented_by: docs/plans/2026-07-14-controlled-web-ingestion-topology-implementation.md
---

# Web Ingest Gate: Repository Topology and ETHOS Adoption Design

## Status

Active. This approved design is the implementation boundary for the repository reorganization
and for subsequent ETHOS adoption. It does not authorize a standing service,
unbounded crawling, direct RAG delivery, MCP/default-tool registration, Hermes
or Open WebUI integration.

## 1. Root Position

The repository is **Web Ingest Gate**: the admission gate and redacted-evidence
contract for web ingestion (DR-0006). Acquisition and extraction belong to
replaceable adapters. The file path keeps its earlier name because historical
records link it.

It receives a declared ingestion intent, proves that the target and requested
route are admissible, performs bounded acquisition through a replaceable
adapter, and emits a body-redacted receipt. Promotion is explicit; the RAG
bridge is an auditable interface whose default sink is `null`.

```text
Intent -> Policy -> Route -> Acquisition -> Receipt -> Promotion -> Bridge -> Evidence
```

Benchmarking is therefore a quality and evidence lane. It is not the product
identity. Firecrawl, Crawl4AI, Crawlee, Scrapy plus Trafilatura, and Jina Reader
are candidate adapters or measured baselines, not repository owners.

## 2. Invariants

1. Every ingestion request declares URL, purpose, mode, page budget, timeout,
   and stage root.
2. Public-target validation, every redirect hop, robots, MIME, route budget,
   and final adapter-reported source URL are independently admitted.
3. Body, HTML, Markdown, raw responses, credentials, private targets, and
   account-state data never enter tracked receipts or evidence.
4. Duplicate content may be staged for audit but may not be promoted.
5. Promotion and bridge preparation require explicit confirmation. The default
   bridge has no sink and performs no RAG delivery.
6. Firecrawl is only an on-demand, disposable, loopback-only adapter. It never
   becomes a standing daemon or a shared dependency of another local service.
7. Framework changes, policy changes, image/provenance changes, Compose changes,
   new targets, or a new integration surface require fresh evidence.

## 3. Terminal Topology

```text
.
├── AGENTS.md
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── VERSION
├── pyproject.toml
├── uv.lock
├── .config/
│   ├── checks/
│   ├── ci/
│   └── mise/
├── .ethos/
│   ├── profile.toml
│   └── release.toml
├── .github/workflows/
├── docs/
│   ├── README.md
│   ├── architecture/
│   ├── decisions/
│   ├── evidence/          captured chronicle records
│   ├── guides/
│   ├── history/           captured migration history
│   ├── plans/
│   └── reference/
├── evidence/
│   ├── benchmarks/
│   ├── claims/
│   └── verification/
├── openspec/
│   ├── README.md
│   ├── config.yaml
│   ├── changes/
│   └── specs/
├── src/web_ingestion/
│   ├── __init__.py
│   ├── attestation.py
│   ├── bridge.py
│   ├── cli.py
│   ├── contracts.py
│   ├── controller.py
│   ├── declarations.py
│   ├── integrity.py
│   ├── policy.py
│   ├── presentation.py
│   ├── runtime.py
│   ├── schema.py
│   ├── staging.py
│   ├── tdm.py
│   ├── transport.py
│   ├── validation.py
│   ├── adapters/
│   │   ├── __init__.py
│   │   ├── firecrawl.py
│   │   └── static.py
│   └── supply_chain/
│       ├── __init__.py
│       └── provenance.py
├── system/
│   ├── policies/
│   ├── projections/
│   ├── schemas/
│   ├── supply-chain/
│   └── surfaces.toml
├── tests/
│   ├── contract/
│   ├── integration/
│   └── unit/
├── tools/
│   ├── __init__.py
│   ├── benchmark/
│   └── ci/
├── .editorconfig
├── .gitattributes
└── .gitignore
```

The topology adopts ETHOS's semantic discipline, not its product size. This is a single Python
package and one controlled CLI; it does not require an ETHOS monorepo, product packages, a
separate runtime database, or a copy of ETHOS internals.

## 4. Code Contracts

### 4.1 `src/web_ingestion/`

| Unit                         | Owns                                                            | Does not own                              |
| ---------------------------- | --------------------------------------------------------------- | ----------------------------------------- |
| `contracts.py`               | request, receipt, outcome, error types                          | transport, policy side effects            |
| `declarations.py`            | reviewed policy, routing and workload declarations              | HTTP or admission decisions               |
| `policy.py`                  | target, redirect, robots, MIME and budget decisions             | HTTP connection or persistence            |
| `tdm.py`                     | TDM Reservation Protocol file and response evaluation           | fetching or admission decisions           |
| `transport.py`               | bounded public HTTP fetches and their TLS trust                 | extraction, promotion or routing          |
| `controller.py`              | request lifecycle and route selection                           | adapter-specific protocol details         |
| `staging.py`                 | receipt validation, digest dedupe, explicit promotion           | content extraction                        |
| `bridge.py`                  | promoted-receipt validation and sinkless manifest               | default delivery sink                     |
| `integrity.py`               | per-stage-root issuer keys, signatures and offline verification | receipt storage or publication            |
| `attestation.py`             | in-toto Statement v1 and DSSE envelope mapping                  | receipt storage or delivery               |
| `schema.py`                  | tracked JSON schema validation for records                      | domain admission decisions                |
| `presentation.py`            | one result frame and structured diagnostics                     | command semantics                         |
| `adapters/static.py`         | in-memory static extraction                                     | persistent service lifecycle              |
| `adapters/firecrawl.py`      | loopback Firecrawl request protocol                             | host policy admission or daemon lifecycle |
| `runtime.py`                 | disposable Compose topology lifecycle and zero-resource check   | request policy or a standing service      |
| `validation.py`              | reviewed workload validation and its redacted evidence          | new targets or admission                  |
| `supply_chain/provenance.py` | reviewed digest, platform and local image identity              | image acquisition or adapter routing      |
| `cli.py`                     | explicit user commands and argument contract                    | raw Firecrawl public API exposure         |

The stable executable is a `web-ingest` console command defined in
`pyproject.toml`. No root-level implementation module remains after migration.

### 4.2 `system/`

`system/` holds declarative, reviewed repository truth:

| Root                   | Contents                                                                                                                       |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| `system/policies/`     | ingestion policy and authorized workload declarations                                                                          |
| `system/projections/`  | route map and disposable Compose projection                                                                                    |
| `system/supply-chain/` | reviewed images and Firecrawl provenance records                                                                               |
| `system/schemas/`      | policy, authorized workloads, routing, staged receipt, promoted receipt, refusal receipt, bridge manifest and evidence schemas |
| `system/surfaces.toml` | native runtime surface inputs the repository's runtime lanes read                                                              |

No secrets, runtime state, bodies, or generated result files belong here.

### 4.3 `tools/`

`tools/ci/` is the owner of every CI command. `.config/ci/verification.toml` sets the parameters
of the verification model that ETHOS ships, `.config/ci/pipeline.cue` instantiates it, and
`ethos lane project` compiles `.github/workflows/verify.yml` from them; each
hosted job installs the locked toolchain with mise and runs the full ETHOS proof, so the pipeline
stays a thin projection over those scripts rather than a copy of Python, shell, security, or
documentation logic. `tools/benchmark/` owns the
framework comparison lane and its case table. The Firecrawl runtime lifecycle and workload
validation belong to the product (`web-ingest`), and image acquisition is the native
`docker compose pull --policy always` of the reviewed digests.

## 5. Documentation and Evidence Kernel

The documentation root follows the ETHOS role homes declared in the installed paradigm
(`[documents] role_homes` and `role_home`):

| Role home       | Contents in this repository                                    |
| --------------- | -------------------------------------------------------------- |
| `governance/`   | none yet                                                       |
| `architecture/` | topology and data-flow explanation                             |
| `reference/`    | stable contracts, CLI, runtime validation and repository rules |
| `guides/`       | first-run and ETHOS adopter guidance                           |
| `decisions/`    | decision records                                               |
| `research/`     | none yet; dated evidence and closeouts are captured records    |
| `plans/`        | approved implementation plans only                             |

Attached roles have no home: an index lives with the pages it indexes, and a history page lives
with the pages it records. The captured `docs/evidence/chronicle/` and `docs/history/` records
keep their paths because `evidence/claims/` and `.gitattributes` name them by path, so they are
not current role homes. Each canonical document has front matter naming its subject, role, state
and relations. Dated evidence remains under `evidence/`; documents interpret it but do not
duplicate raw records.

## 6. Benchmark and Evidence Lanes

The framework comparison lane lives in `tools/benchmark/`. Its measurements and the candidate
matrix are evidence for route admission, not the runtime's source of truth.

The retained evidence classes are:

1. `evidence/benchmarks/`: candidate comparisons and dated benchmark summaries;
2. `evidence/verification/`: publication, local matrix, security, runtime and cleanup receipts;
3. `evidence/claims/`: digest-bound claims that name the docs or records they carry;
4. generated local output: ignored and disposable, never promoted merely because it exists.

## 7. ETHOS Adoption

The repository is an ETHOS adopter (DR-0001): `.ethos/profile.toml` binds the profile and its
domain proof gates, and ETHOS owns the delivery loop:

```text
status -> plan -> prove -> land -> publish
```

The repository owns its domain gates:

- policy and redaction contract;
- system schema validation;
- the locked toolchain and Python matrix that `.config/mise/config.toml` declares and
  `.config/ci/verification.toml` instantiates;
- Firecrawl provenance;
- authorized runtime validation and teardown;
- GitHub Actions hosted observations, distinct from local proof.

ETHOS source code is not vendored; the repository does not take a runtime dependency on ETHOS.

## 8. Migration Record

The migration that produced this topology is recorded in the implementation plan
(`docs/plans/2026-07-14-controlled-web-ingestion-topology-implementation.md`) and the dated
migration history (`docs/history/2026-07-15-topology-migration.md`).

## 9. Acceptance

The current acceptance for a change is the ETHOS proof at its exact head together with the
hosted GitHub Actions result; the maintained invariants are in section 2 and in
[Contracts](../reference/contracts.md). Dated local proof and runtime validation records are kept
under `evidence/verification/`.

## 10. Non-Goals

- No standing crawler or Firecrawl daemon.
- No arbitrary public or private target access.
- No body persistence or RAG corpus synchronization.
- No MCP, default Agent, Hermes or Open WebUI integration.
- No copying of ETHOS's product topology, packages, claims store or internal
  state into this repository.
