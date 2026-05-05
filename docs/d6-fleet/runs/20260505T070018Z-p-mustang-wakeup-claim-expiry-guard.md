# P-MUSTANG Wakeup Claim Expiry Guard

**Lane:** P-MUSTANG  
**Mode:** no-device/source-only  
**Source ref:** `9f223c03a86fdd2be05acbaa30f9f9a3b835ed8d` before this change

## Result

Added a freshness guard for P-MUSTANG 018 wakeup packets so the embedded claim
plan window is checked as part of packet freshness. A wakeup packet can now be
source-current but operationally stale if its printed board rows and lock owner
timestamps have expired.

## Why

The operator is unavailable and the latest Porcelain path remains blocked on
attended 018 board rows, build-machine locks, and shared Pixel resources. The
existing packets were useful, but their embedded claim rows expire quickly. This
change makes the safe next action explicit: regenerate the claim plan when the
operator returns instead of applying stale timestamps from an old packet.

## Verification

- `bash -n` on the changed P-MUSTANG packet/checker scripts and tests.
- `./scripts/test-p-mustang-018-wakeup-packet-current.sh`
- `./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`
- `./scripts/test-p-mustang-018-wakeup-packet.sh`
- `./scripts/test-p-mustang-018-attended-preflight.sh`
- `./scripts/test-p-mustang-watcher-source-ref-env.sh`
- `./scripts/test-p-mustang-018-lock-source-ref-guard.sh`
- `./scripts/test-p-mustang-018-blocker-summary.sh`
- `git diff --check` for the changed files

## Safety

No `adb`, `fastboot`, `say`, board edits, lock edits, cable-dependent checks, or
phone commands were run.
