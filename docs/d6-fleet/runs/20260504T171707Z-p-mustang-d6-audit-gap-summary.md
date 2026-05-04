# 20260504T171707Z P-MUSTANG D6 Audit Gap Summary

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device D6 blocker handoff

## Purpose

Group the retained D6 audit `GAP` lines into a small operator-readable summary
inside the P-MUSTANG wake-up packet. The packet already retained the raw
`d6-audit-gaps.txt`; this adds `d6-audit-gap-summary.txt` so the current block
can be read as broad gates instead of 25 individual fields.

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Change

`scripts/prepare-p-mustang-018-wakeup-packet.sh` now writes:

```text
d6_audit_gap_summary_file=<packet run dir>/d6-audit-gap-summary.txt
d6_gap_summary_result=<summary result>
d6_gap_bucket_builtin_shell_display=<yes|no>
d6_gap_bucket_usb_keyboard_input=<yes|no>
d6_gap_bucket_rootfs_persistence=<yes|no>
d6_gap_bucket_recovery_reproduction=<yes|no>
d6_gap_bucket_evidence_paths=<yes|no>
d6_gap_unknown_keys=<comma-separated keys or none>
d6_gap_minimum_next_step=<next source-backed step>
```

`scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh` now exposes the
mirrored local summary path plus the remote summary result and minimum next
step. Fixture tests cover populated D6 gap files and the recovery evidence key
classification.

## Verification

Local syntax and fixture checks:

```sh
bash -n scripts/prepare-p-mustang-018-wakeup-packet.sh scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-018-wakeup-packet.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
```

Results:

```text
PASS p-mustang-018-wakeup-packet
PASS p-mustang-018-build-machine-wakeup-packet
```

Post-push build-machine fixture checks:

```sh
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && git fetch --quiet origin main && git merge --ff-only origin/main'
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && bash -n scripts/prepare-p-mustang-018-wakeup-packet.sh scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh && ./scripts/test-p-mustang-018-wakeup-packet.sh && ./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh'
```

Result:

```text
129af83f6da65dfbdd3a836e2ebc553aea6d98a2
PASS p-mustang-018-wakeup-packet
PASS p-mustang-018-build-machine-wakeup-packet
```

Build-machine wake-up packet mirror:

```sh
./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote --minutes 45
```

Result: expected `rc=3`.

Key fields:

```text
wrapper_result=REMOTE_PACKET_BLOCKED
wrapper_source_ref=129af83f6da65dfbdd3a836e2ebc553aea6d98a2
sync_remote=yes
local_run_dir=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T171707Z
local_d6_audit_gap_file=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T171707Z/d6-audit-gaps.txt
local_d6_audit_gap_summary_file=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T171707Z/d6-audit-gap-summary.txt
remote_mustang_018_source_ref=129af83f6da65dfbdd3a836e2ebc553aea6d98a2
remote_d6_audit_result=FAIL_D6_INCOMPLETE
remote_d6_audit_gap_count=25
remote_d6_gap_summary_result=BLOCKED_D6_INCOMPLETE
remote_d6_gap_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
```

Retained gap summary:

```text
d6_gap_summary_result=BLOCKED_D6_INCOMPLETE
d6_gap_line_count=25
d6_gap_bucket_builtin_shell_display=yes
d6_gap_bucket_usb_keyboard_input=yes
d6_gap_bucket_rootfs_persistence=yes
d6_gap_bucket_recovery_reproduction=yes
d6_gap_bucket_evidence_paths=yes
d6_gap_unknown_keys=none
d6_gap_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
```

## Outcome

Ready, still blocked. The latest wake-up packet now states the minimum next
source-backed step directly: the attended 018 module/bind audit must run before
Pixel rootfs persistence work can be meaningful. Porcelain remains blocked on
operator availability, board/lock ownership, keyboard proof, and the D6
rootfs/persistence/recovery/reproduction evidence gates.
