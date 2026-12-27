# Design

## Context

The timeout probe compared the current `2.10.30` image with direct network baselines only and
listed the missing old-image comparison among its limits. The pre-refresh provenance (parent of
`7c6fc59`) records the `2.10.19` API image by digest
`ghcr.io/firecrawl/firecrawl@sha256:e6860ab406e738b632cc41b02a54085575909a1da1fbe4b3577b8339257fee70`.

## Goals / Non-Goals

Goals: compare the old and current API images in one window through the same probe steps and
record the result as a body-redacted evidence file.
Non-goals: no code, provenance, Compose projection, deadline or policy change; the old image is
not added to the reviewed pinned set.

## Decisions

- Keep every other service at the current reviewed digests and swap only the `api` image through
  an untracked Compose override, so the comparison isolates the API image.
- Run both variants through one disposable loopback topology each, in order, within one host
  ticket, and verify zero containers, volumes, networks and listeners after each variant.
- Remove the pulled `2.10.19` image after the run; the host returns to the reviewed pinned set.
- Keep the result as its own dated evidence record instead of editing the probe record.

### Alternatives

- Running the variants concurrently was rejected: it would mix host CPU and network contention
  between the two measurements.

## Risks / Trade-offs

- One window and two crawl rounds per variant; the network was slower than in the probe window
  (ten direct pages 26–28 s against 21.6–23.5 s).
- The second `2.10.19` crawl completed without valid pages; its cause was not recorded.

## Migration Plan

No migration; the file is additive.
