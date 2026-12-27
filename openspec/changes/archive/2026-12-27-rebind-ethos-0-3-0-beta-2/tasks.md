# Tasks

## 1. Pin

- [x] 1.1 Move `"github:HengYangDS/ethos"` in `.config/mise/config.toml` from 0.3.0-beta.1 to
      0.3.0-beta.2 and regenerate `.config/mise/mise.lock` with native `mise lock`; done when the
      lock holds 0.3.0-beta.2 for the declared platforms and the lock check reports no problem.
      (2026-12-27: `mise lock` wrote ETHOS 0.3.0-beta.2 and pruned the 0.3.0-beta.1 entry;
      `mise lock --check --json` reports no problem.)
- [x] 1.2 Rebind the repository runtime to 0.3.0-beta.2 with `ethos hook install` and record the
      rollback digest; done when `ethos status --json` reports 0.3.0-beta.2 with no required gap.
      (2026-12-27: `ethos hook install --root <lane> --runtime <0.3.0-beta.2 runtime> --reason …`
      reported installed; `ethos prove --readiness --execute` reports `pass observed`.)
- [x] 1.3 Record the move under `Unreleased` in `CHANGELOG.md`; done when the lane format check
      passes. (2026-12-27: a bullet under `Unreleased` records the move; the lane format check
      passes.)

## 2. Verification

- [x] 2.1 Check the repository on 0.3.0-beta.2; done when `mise run check` passes and the readiness
      proof passes. (2026-12-27 on commit 632b837: `mise run check` passed under host-admission
      ticket 52208, queued 20:30:27, admitted 20:41:17, released 20:41:42, exit 0; the readiness
      proof reports `pass observed`.)
