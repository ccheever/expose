Type: Run
Status: Complete
Systems: P-MUSTANG, D6, Porcelain
Author: Codex
Date: 2026-05-05
Related: LLP 0134

# P-MUSTANG Effective Preflight Freshness

## Context

The P-MUSTANG wake-up freshness checker reported raw attended-preflight fields from the selected packet, but operators also need the blocker summarizer's effective preflight authority and status. This matters when the local packet has stale or local-only board state but the build-machine wake-up wrapper is authoritative.

## Change

The build-machine wake-up packet wrapper now copies the remote packet's `attended_preflight_effective_*` fields. The wake-up freshness checker emits those fields for both wrapper and authoritative packet summaries, and `check-p-mustang-lane-status.sh` publishes them into lane status.

## Verification

- `bash -n scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-attended-preflight.sh`
- `./scripts/test-p-mustang-018-wakeup-packet-current.sh`
- `./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`
- `./scripts/test-p-mustang-018-wakeup-packet.sh`
- `./scripts/test-p-mustang-watcher-source-ref-env.sh`
- `./scripts/test-p-mustang-018-blocker-summary.sh`
- `./scripts/test-p-mustang-018-attended-preflight.sh`
- `./scripts/test-p-mustang-018-lock-source-ref-guard.sh`
- `git diff --check -- scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-attended-preflight.sh`

No board rows, locks, adb, fastboot, phone path, operator prompts, or `say` were used.
