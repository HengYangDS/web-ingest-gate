# Proposal

## Why

The owner chose `data-department-recruitment` as the named consumer pilot for Web Ingest Gate on
2026-12-27. That session proposed the first authorized workload, `recruitment-spark-releases`, to
check the Apache Spark release line cited by its `data-stack-paradigm-research-engineer` open-book
fixed-version materials against the official release page. `system/policies/authorized-workloads.json`
currently lists only three reviewed workloads, so this request is refused with
`workload_not_authorized`. Adding an authorized workload also makes `web-ingest validate-workloads`
fail, because `validation.load_workloads` requires the allowlist workload set to equal its
three-workload reviewed set.

## What Changes

- Add the `recruitment-spark-releases` workload to `system/policies/authorized-workloads.json`
  (`https://spark.apache.org/releases/`, mode `static`, `max_pages` 1, `timeout_seconds` 45).
- `validation.load_workloads` requires the three reviewed workload ids to be present in the
  declaration and returns only those three, so other admitted workloads neither trigger a drift
  failure nor enter the runtime-validation evidence record.
- State the reviewed-set boundary in `docs/reference/runtime-validation.md` and add a test that an
  extra authorized workload is kept out of the reviewed set.
- Record the admission packet below and the change in the changelog.

## Admission packet

| Field            | Decision evidence                                                                                                                                                                                                                                                     |
| ---------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Target and owner | `https://spark.apache.org/releases/`, an Apache Software Foundation public release page. Accountable owner of the purpose: the data-department-recruitment session; this repository owns the gate admission. Not inherited from another packet.                       |
| Purpose          | `check the Apache Spark release line cited by the data-stack-paradigm-research-engineer open-book fixed-version materials (Q01: Spark 4.0.x, DuckDB 1.4.x, Trino 476) against the official release page, as fixed-version and source calibration evidence`            |
| Data class       | Public HTML only. Staged receipts record metadata and digests; the body stays in memory and is never persisted. Receipts and offline verification output are kept in the consumer repository as static evidence.                                                      |
| Budget           | Route `static`, `max_pages` 1, `timeout_seconds` 45, no retry, stop at the first success or refusal.                                                                                                                                                                  |
| Robots and MIME  | `https://spark.apache.org/robots.txt` lists only a `Sitemap` line and no Disallow rule; the page answers HTTP 200 with `text/html;charset=UTF-8` and no redirect (read 2026-12-27 07:27 CST). The controller still evaluates robots and revalidates the final target. |
| Route and sink   | In-memory static Trafilatura route; no Firecrawl topology; sink remains `null`.                                                                                                                                                                                       |
| Runtime topology | None; the static route starts no container, listener or service.                                                                                                                                                                                                      |
| Proof plan       | Schema validation, unit test for the reviewed-set boundary, the repository test suite, and a full ETHOS proof of the new head.                                                                                                                                        |

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The repository's own invariants are stated by DR-0006 and the schemas; `skip_specs: true`
applies.

## Impact

- Affected files: `system/policies/authorized-workloads.json`, `src/web_ingestion/validation.py`,
  `tests/unit/test_workload_validation.py`, `docs/reference/runtime-validation.md`,
  `CHANGELOG.md`, and the new Change documents.
- No breaking change to the CLI, the schemas or the reviewed three-workload runtime-validation set.
- Out of scope: any other target, browser or crawl workload, a consumer repository change, and
  re-running the Firecrawl runtime validation.
