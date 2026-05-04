# 20260504T190331Z P-MUSTANG Authoritative Packet Freshness

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Status: ready, no phone run
Classification: no-device wake-up packet guard

## Summary

The P-MUSTANG wake-up freshness checker now accepts both packet surfaces:

- the Mac-side mirrored wrapper summary, which carries `wrapper_*` and
  `remote_*` fields;
- the authoritative build-machine packet summary, which carries direct
  `packet_result`, `mustang_018_source_ref`, D6 audit, gap-summary, and
  candidate-scan fields.

This closes a no-device handoff gap: running the checker directly on
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets/latest/summary.txt`
on build-machine now reports `packet_freshness_result=CURRENT` instead of
misclassifying the packet as stale because wrapper-only keys are absent.

No `adb`, `fastboot`, board edits, lock writes, `say`, or phone commands were
run.

## Changes

- `scripts/check-p-mustang-018-wakeup-packet-current.sh`
  - Detects `summary_kind=wrapper` vs. `summary_kind=authoritative_packet`.
  - Preserves the existing wrapper output contract.
  - Maps authoritative packet fields into the existing `remote_*` output keys
    so status consumers still see the same D6, next-step, and candidate-scan
    names.
- `scripts/test-p-mustang-018-wakeup-packet-current.sh`
  - Adds current/stale fixtures for authoritative packet summaries alongside
    the existing wrapper and missing-summary cases.

## Verification

```text
bash -n scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
PASS p-mustang-018-wakeup-packet-current

./scripts/check-p-mustang-018-wakeup-packet-current.sh --summary /Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T185824Z/local-wrapper-summary.txt
packet_freshness_result=CURRENT
summary_kind=wrapper
freshness_gap_count=0

ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && bash -s -- --summary /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets/latest/summary.txt --expected-source-ref e77a5d492fb3caa40e29bf08f282e28493be172d' < scripts/check-p-mustang-018-wakeup-packet-current.sh
packet_freshness_result=CURRENT
summary_kind=authoritative_packet
freshness_gap_count=0
remote_d6_audit_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
remote_candidate_scan_result=NO_READY_CANDIDATES
```

## Result

P-MUSTANG remains blocked exactly where it was: the next D6 step is still the
attended 018 module/bind audit before rootfs persistence. This change makes the
operator wake-up packet easier to validate on either side of the Mac/build-machine
handoff without touching Porcelain.
