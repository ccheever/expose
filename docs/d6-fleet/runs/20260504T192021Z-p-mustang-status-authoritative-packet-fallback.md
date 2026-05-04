# 20260504T192021Z P-MUSTANG Status Authoritative Packet Fallback

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Status: blocked, no phone run
Classification: no-device status evidence plumbing

## Summary

`scripts/check-p-mustang-lane-status.sh` now falls back to the authoritative
build-machine wake-up packet summary when the Mac-side wrapper mirror is not
present. This lets remote no-device status checks preserve the current 018 D6
audit and next-step fields instead of reporting
`NOT_CHECKED_NO_LOCAL_MIRROR` on build-machine.

No `adb`, `fastboot`, board edits, lock writes, `say`, or phone commands were
run.

## Changes

- `scripts/check-p-mustang-lane-status.sh`
  - Adds `P_MUSTANG_018_AUTHORITATIVE_WAKEUP_PACKET_SUMMARY`.
  - Selects the authoritative packet fallback when the default wrapper mirror
    is absent and the authoritative packet exists.
  - Records `mustang_018_build_machine_wakeup_summary`,
    `mustang_018_build_machine_wakeup_summary_source`, and
    `mustang_018_build_machine_wakeup_summary_kind`.
- `scripts/test-p-mustang-018-attended-preflight.sh`
  - Adds an authoritative packet fixture for the no-wrapper remote-status case.

## Verification

```text
bash -n scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
git diff --check -- scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh
```

## Result

P-MUSTANG remains blocked on the attended 018 module/bind audit before rootfs
persistence. This change only improves unattended status visibility for the
already prepared wake-up packet.
