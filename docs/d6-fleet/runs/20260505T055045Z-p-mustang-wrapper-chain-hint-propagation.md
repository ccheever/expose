# P-MUSTANG Wrapper Chain Hint Propagation

Date: 2026-05-05T05:50:45Z

Lane: P-MUSTANG / Pixel 10 Pro XL Porcelain `mustang` / serial `58160DLCQ001ZL`

Attention class: source-only, no-device

## Context

Porcelain remains blocked on the attended 018 module/bind audit. The operator is
asleep and unavailable, so no phone commands, ADB/fastboot probes, cable checks,
board edits, lock creation, or `say` alerts were run.

After the Green-derived deferred-probe chain hint was surfaced, the
build-machine wake-up wrapper carried the hint, but the local
`check-p-mustang-lane-status.sh` freshness import did not copy those keys into
the status file. That left local wake-up packets reporting an effective
Green-derived `deferred_probe_detail` while the adjacent chain-hint fields stayed
`missing`.

## Change

`check-p-mustang-lane-status.sh` now imports the build-machine wrapper's:

- `remote_green_module_bind_audit_018_review_deferred_probe_chain_hint`
- `remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status`
- `remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint`
- `remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status`
- matching remote P-MUSTANG review-packet chain-hint fields

The attended preflight fixture now asserts that a current build-machine wrapper
propagates the chain hint into both the wrapper-derived status keys and the
effective Green 018 status fields.

## Validation

No-device validation passed for:

- `bash -n scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh`
- `scripts/test-p-mustang-018-attended-preflight.sh`
- `scripts/test-p-mustang-018-blocker-summary.sh`
- `scripts/test-p-mustang-018-wakeup-packet.sh`
- `scripts/test-p-mustang-018-wakeup-packet-current.sh`
- `scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`
- `scripts/test-p-mustang-status-d6-manifest.sh`
- `scripts/test-p-mustang-018-next-action.sh`
- `scripts/test-p-mustang-018-review-packet.sh`
- `git diff --check`
