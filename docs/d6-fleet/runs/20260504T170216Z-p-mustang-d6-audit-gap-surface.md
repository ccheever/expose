# 20260504T170216Z P-MUSTANG D6 Audit Gap Surface

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device D6 blocker handoff

## Purpose

Expose the actual D6 audit gap keys and retained audit log path through the
normal P-MUSTANG status, blocker, watcher, wake-up packet, and build-machine
wrapper surfaces. Previously those artifacts showed only `FAIL_D6_INCOMPLETE`
and a gap count, which was not enough to see what was missing without rerunning
or hunting for the audit output.

## Change

New fields:

```text
d6_audit_gap_keys=<comma-separated audit GAP keys>
d6_audit_log=<retained d6-audit.txt path>
remote_d6_audit_gap_keys=<comma-separated remote audit GAP keys>
remote_d6_audit_log=<remote retained d6-audit.txt path>
```

Updated:

- `scripts/check-p-mustang-max77759-intake.sh`
- `scripts/check-p-mustang-lane-status.sh`
- `scripts/summarize-p-mustang-018-blocker.sh`
- `scripts/prepare-p-mustang-018-wakeup-packet.sh`
- `scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh`
- `scripts/watch-p-mustang-lane-status.sh`
- `scripts/watch-p-mustang-build-machine-status.sh`
- related no-device fixture tests

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Verification

Local fixture checks:

```sh
bash -n scripts/check-p-mustang-max77759-intake.sh scripts/check-p-mustang-lane-status.sh scripts/summarize-p-mustang-018-blocker.sh scripts/prepare-p-mustang-018-wakeup-packet.sh scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh scripts/test-p-mustang-status-d6-manifest.sh scripts/test-p-mustang-018-blocker-summary.sh scripts/test-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-status-d6-manifest.sh
./scripts/test-p-mustang-018-blocker-summary.sh
./scripts/test-p-mustang-018-wakeup-packet.sh
./scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
```

Results:

```text
PASS p-mustang-status-d6-manifest
PASS p-mustang-018-blocker-summary
PASS p-mustang-018-wakeup-packet
PASS p-mustang-watcher-source-ref-env
PASS p-mustang-018-build-machine-wakeup-packet
```

Post-push build-machine fixture checks:

```sh
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && git fetch --quiet origin main && git merge --ff-only origin/main'
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && ./scripts/test-p-mustang-status-d6-manifest.sh && ./scripts/test-p-mustang-018-blocker-summary.sh && ./scripts/test-p-mustang-018-wakeup-packet.sh && ./scripts/test-p-mustang-watcher-source-ref-env.sh && ./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh'
```

Result:

```text
a12f9c7a27421dce3a0cf5bfb4b95e381abe519b
PASS p-mustang-018-build-machine-wakeup-packet
```

Build-machine no-device status:

```sh
./scripts/check-p-mustang-lane-status.sh \
  --status-file /tmp/p-mustang-d6-gap-status-build.a1y5ky/status.txt
```

Result: expected `rc=3`.

Key fields:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_source_ref=a12f9c7a27421dce3a0cf5bfb4b95e381abe519b
mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
mustang_018_attended_preflight_gap_count=17
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
d6_audit_gap_keys=manifest:expose_kernel_active,manifest:expose_pid1,manifest:no_stock_init,manifest:host_repeatable_boot,manifest:built_in_display_text,manifest:expose_kernel_evidence,manifest:expose_pid1_evidence,manifest:no_stock_init_evidence,manifest:host_repeatable_boot_evidence,manifest:display_text_evidence,usb_keyboard_candidate,manifest:keyboard_shell_input,manifest:keyboard_shell_input_evidence,manifest:rootfs_write_readback,manifest:reboot_persistence,manifest:power_cycle_persistence,manifest:image_source_partition_recovery_doc,manifest:non_operator_reproduction,manifest:evidence_control_transition,manifest:rootfs_write_readback_evidence,manifest:reboot_persistence_evidence,manifest:power_cycle_persistence_evidence,manifest:image_source_partition_recovery_evidence,manifest:non_operator_reproduction_evidence,manifest:evidence_control_transition_evidence
d6_audit_log=/tmp/p-mustang-d6-gap-status-build.a1y5ky/d6-audit.txt
```

Build-machine wake-up packet mirror:

```sh
./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote --minutes 45
```

Result: expected `rc=3`.

Key fields:

```text
wrapper_result=REMOTE_PACKET_BLOCKED
wrapper_source_ref=a12f9c7a27421dce3a0cf5bfb4b95e381abe519b
sync_remote=yes
remote_mustang_018_source_ref=a12f9c7a27421dce3a0cf5bfb4b95e381abe519b
remote_d6_audit_result=FAIL_D6_INCOMPLETE
remote_d6_audit_gap_count=25
remote_d6_audit_gap_keys=manifest:expose_kernel_active,manifest:expose_pid1,manifest:no_stock_init,manifest:host_repeatable_boot,manifest:built_in_display_text,manifest:expose_kernel_evidence,manifest:expose_pid1_evidence,manifest:no_stock_init_evidence,manifest:host_repeatable_boot_evidence,manifest:display_text_evidence,usb_keyboard_candidate,manifest:keyboard_shell_input,manifest:keyboard_shell_input_evidence,manifest:rootfs_write_readback,manifest:reboot_persistence,manifest:power_cycle_persistence,manifest:image_source_partition_recovery_doc,manifest:non_operator_reproduction,manifest:evidence_control_transition,manifest:rootfs_write_readback_evidence,manifest:reboot_persistence_evidence,manifest:power_cycle_persistence_evidence,manifest:image_source_partition_recovery_evidence,manifest:non_operator_reproduction_evidence,manifest:evidence_control_transition_evidence
remote_d6_audit_log=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets/20260504T170216Z/d6-audit.txt
local_run_dir=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T170216Z
```

Build-machine no-device watcher:

```sh
./scripts/watch-p-mustang-lane-status.sh \
  --status-root /tmp/p-mustang-d6-gap-watch-build.QvdUem \
  --interval-seconds 1 \
  --max-iterations 1
```

Result: expected `rc=3`; progress and final summaries carried the same
`d6_audit_gap_keys` and `d6_audit_log` fields with
`final_result=TIMEOUT_BASELINE_STATUS`.

## Outcome

Ready, still blocked. The wake-up artifacts now spell out exactly which D6
contract gates are missing. The current blocker remains physical/operator:
018 cannot run until the operator returns and P-MUSTANG owns the board rows and
lock owner files.
