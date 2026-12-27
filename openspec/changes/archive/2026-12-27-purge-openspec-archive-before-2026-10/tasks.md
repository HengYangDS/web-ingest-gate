# Tasks

## 1. Delete the archive

- [x] 1.1 Remove the five archived Change directories dated before 2026-10-01 from
      `openspec/changes/archive/`; done when `ls openspec/changes/archive` lists only names dated
      2026-10-01 or later. (2026-12-27: deleted 2026-07-14-governance-closeout,
      2026-07-15-dual-hosted-delivery, 2026-07-15-dual-hosted-delivery-archive-reconciliation,
      2026-07-15-dual-hosted-delivery-closeout and 2026-07-19-repair-proof-contract; 92 archived
      Changes dated 2026-10-01 or later remain.)
- [x] 1.2 Commit the deletion with the Change; done when the Lane format check passes.
      (2026-12-27 on commit fe42752: `ethos lane format --check --json` passes.)

## 2. Verification

- [x] 2.1 Check the repository; done when the check and the readiness proof pass. (2026-12-27 on
      commit fe42752: `mise run check` passed under host-admission ticket 62905, queued
      21:07:28, admitted 21:24:14, released 21:24:43, exit 0; the readiness proof reports
      `pass observed`.)
