# 20260504T170828Z P-MUSTANG D6 Audit Gap File

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device D6 blocker handoff

## Purpose

Retain a human-readable `d6-audit-gaps.txt` alongside the existing D6 audit log
inside the P-MUSTANG wake-up packet. The wrapper also exposes the mirrored local
paths so the operator can open the gap list directly after waking up instead of
parsing a long key/value field.

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Change

`scripts/prepare-p-mustang-018-wakeup-packet.sh` now writes:

```text
d6_audit_gap_file=<packet run dir>/d6-audit-gaps.txt
```

The file contains the `GAP` lines extracted from the retained `d6-audit.txt`.
`scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh` now mirrors and
summarizes:

```text
local_d6_audit_log=<local mirror>/d6-audit.txt
local_d6_audit_gap_file=<local mirror>/d6-audit-gaps.txt
```

Updated fixture tests:

- `scripts/test-p-mustang-018-wakeup-packet.sh`
- `scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`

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

Local smoke:

```sh
./scripts/prepare-p-mustang-018-wakeup-packet.sh --output-root /tmp/p-mustang-d6-gap-file-local.WntSAb --minutes 45
```

Result: expected `rc=3`, with `d6_audit_gap_file` in stdout, summary, and
operator handoff.

Post-push build-machine fixture checks:

```sh
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && git fetch --quiet origin main && git merge --ff-only origin/main'
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && bash -n scripts/prepare-p-mustang-018-wakeup-packet.sh scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh && ./scripts/test-p-mustang-018-wakeup-packet.sh && ./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh'
```

Result:

```text
df1d56560e58cf2d5b069c3459f0793ac6e56673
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
wrapper_source_ref=df1d56560e58cf2d5b069c3459f0793ac6e56673
sync_remote=yes
local_run_dir=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T170828Z
local_d6_audit_log=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T170828Z/d6-audit.txt
local_d6_audit_gap_file=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T170828Z/d6-audit-gaps.txt
remote_mustang_018_source_ref=df1d56560e58cf2d5b069c3459f0793ac6e56673
remote_d6_audit_result=FAIL_D6_INCOMPLETE
remote_d6_audit_gap_count=25
remote_d6_audit_log=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets/20260504T170828Z/d6-audit.txt
```

Retained gap file:

```text
GAP   manifest:expose_kernel_active - expected yes, got no
GAP   manifest:expose_pid1 - expected yes, got no
GAP   manifest:no_stock_init - expected yes, got no
GAP   manifest:host_repeatable_boot - expected yes, got no
GAP   manifest:built_in_display_text - expected yes, got no
GAP   usb_keyboard_candidate - verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW downstream=no hid=no input=no
GAP   manifest:keyboard_shell_input - requires manifest yes plus PROOF_D4_KEYBOARD_CANDIDATE, got manifest=no, verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
GAP   manifest:rootfs_write_readback - expected yes, got no
GAP   manifest:reboot_persistence - expected yes, got no
GAP   manifest:power_cycle_persistence - expected yes, got no
GAP   manifest:image_source_partition_recovery_doc - expected yes, got no
GAP   manifest:non_operator_reproduction - expected yes, got no
GAP   manifest:evidence_control_transition - expected yes, got no
```

The full retained file has 25 gap lines.

## Outcome

Ready, still blocked. The wake-up packet now contains both machine-readable gap
keys and an operator-readable gap file. Porcelain remains blocked on operator
availability, board/lock ownership, physical keyboard proof, and the remaining
D6 manifest/evidence gates.
