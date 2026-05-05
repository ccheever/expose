Type: Run
Status: Complete
Systems: P-MUSTANG, D6, Porcelain
Author: Codex
Date: 2026-05-05
Related: LLP 0134

# P-MUSTANG Status Blocker Reason Surface

## Context

The P-MUSTANG wake-up freshness checker already emitted `remote_blocker_reason` and `remote_safe_unattended_action`, but `check-p-mustang-lane-status.sh` did not copy those fields into the concise lane status. That forced operators to inspect the full packet when the status file already had the selected packet freshness result.

## Change

Added:

- `mustang_018_build_machine_wakeup_remote_blocker_reason`
- `mustang_018_build_machine_wakeup_remote_safe_unattended_action`

to the P-MUSTANG lane status output. Updated attended-preflight fixture coverage for both build-machine wrapper and authoritative packet fallback paths.

## Verification

- `bash -n scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/test-p-mustang-watcher-source-ref-env.sh scripts/test-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-wakeup-packet.sh`
- `./scripts/test-p-mustang-018-attended-preflight.sh`
- `./scripts/test-p-mustang-watcher-source-ref-env.sh`
- `./scripts/test-p-mustang-018-wakeup-packet-current.sh`
- `./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`
- `./scripts/test-p-mustang-018-wakeup-packet.sh`
- `./scripts/test-p-mustang-018-blocker-summary.sh`
- `./scripts/test-p-mustang-018-lock-source-ref-guard.sh`
- `git diff --check -- scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh`

No board rows, locks, adb, fastboot, phone path, operator prompts, or `say` were used.
