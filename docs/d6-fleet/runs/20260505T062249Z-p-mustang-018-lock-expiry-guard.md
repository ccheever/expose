# P-MUSTANG 018 Lock Expiry Guard

Date: 2026-05-05T06:22:49Z

Lane: P-MUSTANG / Pixel 10 Pro XL Porcelain `mustang` / serial `58160DLCQ001ZL`

Attention class: source-only, no-device

## Context

The P-MUSTANG status preflight already rejected lock owner files with missing,
malformed, or expired `expires`/`expires_utc` values. The guarded 018 runner
itself checked lock lane and `source_ref` before `adb`/`fastboot`, but did not
independently enforce the lock expiry field. That left an avoidable direct-run
ambiguity if someone skipped the printed preflight command during an attended
window.

No phone commands, `adb`/`fastboot` probes, board edits, lock creation, cable
checks, or `say` alerts were run.

## Change

`scripts/run-p-mustang-module-bind-audit-018.sh` now records each lock expiry
in the run summary and fails closed before any phone path when a required lock
has:

- no expiry field;
- an unparseable expiry; or
- an expiry at or before the current UTC time.

This matches the existing status preflight and keeps the runner self-contained:
board rows and all filesystem locks must be live, P-MUSTANG-owned, and bound to
the current source ref before `--execute` can reach ADB or fastboot.

## Validation

No-device validation passed for:

- `bash -n scripts/run-p-mustang-module-bind-audit-018.sh scripts/test-p-mustang-018-lock-source-ref-guard.sh scripts/test-p-mustang-018-attended-preflight.sh`
- `scripts/test-p-mustang-018-lock-source-ref-guard.sh`
- `scripts/test-p-mustang-018-attended-preflight.sh`
- `scripts/test-p-mustang-018-claim-plan.sh`
- `scripts/test-p-mustang-018-wakeup-packet.sh`
- `scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`
- `scripts/test-p-mustang-018-blocker-summary.sh`
- `git diff --check -- scripts/run-p-mustang-module-bind-audit-018.sh scripts/test-p-mustang-018-lock-source-ref-guard.sh`

The focused lock fixture now proves source-ref mismatch, expired-lock, and
missing-expiry cases all exit before the stubbed `adb` or `fastboot` binaries
are invoked.
