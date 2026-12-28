# Tasks

## 1. Verify the promoted receipt at the bridge

- [x] 1.1 Verify the promoted receipt signature in `RagBridge` with the caller's public key;
      add `--public-key` to `prepare-rag` and pass the stage root public key in validation.
      Done when the bridge and CLI tests pass.
- [x] 1.2 Update `docs/reference/cli.md`, `docs/reference/contracts.md` and `CHANGELOG.md`. Done
      when `check_documentation.py` passes and `mise run check` exits 0 on the lane head.
