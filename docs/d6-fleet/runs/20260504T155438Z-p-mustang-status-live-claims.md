# 20260504T155438Z P-MUSTANG Status Live Claims

Lane: `P-MUSTANG`
Attention: unattended / no-device preflight hygiene
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Objective

Make the 018 attended preflight become ready when the board and filesystem locks
are actually claimed, without requiring a fresh dry-run summary just to refresh
claim snapshots. The selected 018 summary should remain the artifact-gate
source; the board and lock gates should read the live board and lock root.

## Change

`scripts/check-p-mustang-lane-status.sh` now reads current claim state from:

```text
BOARD_FILE=docs/d6-fleet/board.md
LOCK_ROOT=$HOME/.expose/d6-fleet/locks
```

and uses those live values for:

```text
mustang_018_board_*_lane
mustang_018_board_*_expires
mustang_018_lock_*_lane
mustang_018_lock_*_source_ref
mustang_018_lock_*_owner_file
```

The selected raw or attended-wrapper 018 summary still supplies artifact gate,
review-packet, and previous-wrapper fields. This keeps the launcher preflight
aligned with what the remote runner will enforce before any phone path.

## Verification

```text
bash -n scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-blocker-summary.sh scripts/test-p-mustang-status-d6-manifest.sh scripts/test-p-mustang-018-lock-source-ref-guard.sh
./scripts/test-p-mustang-018-attended-preflight.sh
PASS ready status=READY_FOR_018_ATTENDED_EXECUTE gaps=0
PASS missing_lock status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS source_ref_mismatch status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
./scripts/test-p-mustang-018-blocker-summary.sh
PASS p-mustang-018-blocker-summary
./scripts/test-p-mustang-status-d6-manifest.sh
PASS p-mustang-status-d6-manifest
./scripts/test-p-mustang-018-lock-source-ref-guard.sh
PASS p-mustang-018-lock-source-ref-guard
git diff --check -- scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-blocker-summary.sh
```

This is a status/parser-only change. It reads existing board and lock files and
does not create claims, create locks, run SSH, run ADB/fastboot, or touch the
phone.
