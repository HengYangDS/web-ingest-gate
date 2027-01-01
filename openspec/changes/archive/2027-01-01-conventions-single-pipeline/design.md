# Design

## Context

DR-0005 made GitHub the repository's sole hosted delivery plane; the Change
`remove-gitlab-delivery-plane` deleted `.gitlab-ci.yml`, the GitLab runner entry and the GitLab
projection in `.config/checks/ci-projection/policy.toml`, leaving one projection
(`.github/workflows/verify.yml`). The Formatters section of `docs/reference/conventions.md`
still says "the two generated pipeline files" and "generates the pipeline files".

## Goals / Non-Goals

Goal: the conventions page describes the current single pipeline projection.

Non-Goals: changing any formatter option, the projection policy, the workflow, the OpenSpec
carriers, or historical records that name the removed GitLab plane.

## Decisions

- Name the file as "the one generated GitHub pipeline file" and "the pipeline file", and in
  `CONTRIBUTING.md` name the GitHub pipeline and its projection policy source, the two current
  documents that spoke of a plural count or the wrong source.

## Risks / Trade-offs

- None material: the meaning of the paragraph does not change, only the stale count.

## Migration

None.
