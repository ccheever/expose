# P-MUSTANG Lock Owner Path Canonicalization

Date: 2026-05-05T06:12:51Z

Lane: P-MUSTANG / Pixel 10 Pro XL Porcelain `mustang` / serial `58160DLCQ001ZL`

Attention class: source-only, no-device

## Context

The P-MUSTANG 018 claim plan prints build-machine lock creation commands that
create `*.lock/owner` files. The runner and status checker already accepted
that layout, but when a lock was missing their reported fallback owner path was
`$LOCK_ROOT/<resource>/owner`. That could make a wake-up handoff look like the
checker expected a different path than the claim plan printed.

No phone commands, `adb`/`fastboot` probes, board edits, lock creation, cable
checks, or `say` alerts were run.

## Change

`scripts/run-p-mustang-module-bind-audit-018.sh` and
`scripts/check-p-mustang-lane-status.sh` now report the canonical missing-lock
fallback as `$LOCK_ROOT/<resource>.lock/owner`, matching the lock creation
commands from `scripts/print-p-mustang-018-claim-plan.sh`.

The lock reader still accepts existing compatible forms in this order:

- `$LOCK_ROOT/<resource>.lock/owner`
- `$LOCK_ROOT/<resource>.lock/claim.txt`
- `$LOCK_ROOT/<resource>/owner`
- `$LOCK_ROOT/<resource>/claim.txt`
- `$LOCK_ROOT/<resource>.lock`
- `$LOCK_ROOT/<resource>`

This does not authorize a phone run. It only removes a handoff ambiguity before
the attended 018 claim window.

## Validation

No-device validation passed for:

- `bash -n scripts/run-p-mustang-module-bind-audit-018.sh scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-claim-plan.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/test-p-mustang-018-lock-source-ref-guard.sh`
- `scripts/test-p-mustang-018-claim-plan.sh`
- `scripts/test-p-mustang-018-attended-preflight.sh`
- `scripts/test-p-mustang-018-lock-source-ref-guard.sh`
- `scripts/test-p-mustang-018-wakeup-packet.sh`
- `scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`
- `scripts/test-p-mustang-018-blocker-summary.sh`
- `git diff --check`
