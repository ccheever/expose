# P-MUSTANG Green Chain Hint Surface

Date: 2026-05-05T05:43:29Z

Lane: P-MUSTANG / Pixel 10 Pro XL Porcelain `mustang` / serial `58160DLCQ001ZL`

Attention class: source-only, no-device

## Context

Porcelain remains blocked on the attended 018 module/bind audit. The operator is
unavailable, so no P-MUSTANG phone commands, ADB/fastboot probes,
cable-dependent checks, lock creation, board mutation, or `say` alerts were run.

The P-MUSTANG classifier already emits a deferred-probe chain hint for future
Porcelain 018 review packets. The current wake-up path also passively consumes
Green 018 detail, which can teach Porcelain what to look for without touching a
phone.

## Change

The Green 018 passive-review fields now carry:

- `green_module_bind_audit_018_review_deferred_probe_chain_hint`
- `green_module_bind_audit_018_review_deferred_probe_chain_hint_status`
- `green_module_bind_audit_018_review_effective_deferred_probe_chain_hint`
- `green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status`
- matching `remote_green_module_bind_audit_018_review_*` fields in the
  build-machine wake-up wrapper and freshness checker

This keeps the Green-derived source clue visible next to the raw
`deferred_probe_detail` and the effective Green review authority in P-MUSTANG
status, blocker summaries, wake-up packets, build-machine wrapper summaries,
and packet-freshness output.

## Validation

No-device validation passed for:

- `bash -n` on the edited status/blocker/wake-up/freshness scripts
- `scripts/test-p-mustang-018-blocker-summary.sh`
- `scripts/test-p-mustang-018-wakeup-packet.sh`
- `scripts/test-p-mustang-018-wakeup-packet-current.sh`
- `git diff --check`
