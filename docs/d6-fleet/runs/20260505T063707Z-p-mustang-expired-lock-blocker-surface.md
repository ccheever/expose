Type: Run
Status: Complete
Systems: P-MUSTANG, D6, Porcelain
Author: Codex
Date: 2026-05-05
Related: LLP 0134

# P-MUSTANG Expired Lock Blocker Surface

## Context

Porcelain remained blocked before the attended 018 module-bind audit. The current no-device packet showed other-lane lock expiries in the past, but the summary still reported `lock_blocker_expired_resources=none` because the blocker summarizer only trusted explicit preflight gap names or copied remote wrapper fields.

## Change

Updated `scripts/summarize-p-mustang-018-blocker.sh` to parse UTC expiry timestamps and append resources to the expired-resource lists when their expiry time is already past. This runs for direct local status and after build-machine wrapper fields are copied, so stale remote `*_expired_resources=none` fields cannot hide expired blockers when their `*_blocker_expiries` timestamps are present.

Added fixture coverage in `scripts/test-p-mustang-018-blocker-summary.sh` for:

- Direct local lock blocker with an expired timestamp.
- Build-machine wrapper blocker with an expired timestamp but a stale remote `lock_blocker_expired_resources=none`.

## Verification

- `bash -n scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-blocker-summary.sh scripts/test-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/test-p-mustang-watcher-source-ref-env.sh scripts/test-p-mustang-018-lock-source-ref-guard.sh`
- `./scripts/test-p-mustang-018-blocker-summary.sh`
- `./scripts/test-p-mustang-018-wakeup-packet.sh`
- `./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`
- `./scripts/test-p-mustang-018-attended-preflight.sh`
- `./scripts/test-p-mustang-watcher-source-ref-env.sh`
- `./scripts/test-p-mustang-018-lock-source-ref-guard.sh`
- `git diff --check -- scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-blocker-summary.sh`

No board rows, lock files, adb, fastboot, phone path, operator prompts, or `say` were used.
