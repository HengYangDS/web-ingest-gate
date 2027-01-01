# Design

## Context

The sentence was written when ETHOS named projection dry-runs for Python, GitHub and GitLab. The
GitLab mention was removed in 2026-12; the Python mention stayed. With ETHOS 0.3.0-beta.3 the
repository declares one native projection (the GitHub pipeline) and `ethos lane project --check`
is its drift check; `ethos plan --root` previews the plan.

## Goals / Non-Goals

Goal: the guide names commands and flags that exist in the installed ETHOS.

Non-Goals: changing ETHOS or the guide's other sentences.

## Decisions

- Name the two real commands in place of "projection dry-runs": `ethos plan --root` (preview the
  plan) and `ethos lane project --check --root` (check the generated GitHub pipeline).

## Risks / Trade-offs

- If a later ETHOS adds another declared projection, `ethos lane project` already checks every
  declared projection, currently the GitHub pipeline, so the guide stays true.

## Migration

None.
