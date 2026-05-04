# 20260504T122812Z P-MUSTANG 018 Neutral Boot Policy

Lane: `P-MUSTANG`
Status: ready; no phone run
Attention: source/static plus no-device dry-runs

## Result

P-MUSTANG 018 no longer defaults to the reviewed-negative P-GREEN MAX77759
force-path boot image. The dry-run gate now also fails if 018 is pointed at a
non-neutral or force-USB boot policy. The runner now uses:

```text
probe_boot_path=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002/boot.img
probe_boot_expected_sha256=38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3
probe_boot_policy=neutral_common_gki_no_force_usb_comm
probe_boot_policy_status=pass
probe_boot_force_usb_comm_capable=no
probe_boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002 panic=30
```

This keeps the Porcelain 018 payload as a read-only module/bind/supplier
diagnostic instead of silently repeating the closed
`tcpci_maxim.force_usb_comm_capable=1` variable.

## Verification

Build-machine dry-run after syncing commit `3bbeff9`:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T123132Z/summary.txt
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
gate_gap_count=0
probe_boot_status=pass
probe_boot_actual_sha256=38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3
probe_boot_policy=neutral_common_gki_no_force_usb_comm
probe_boot_policy_status=pass
probe_boot_force_usb_comm_capable=no
```

Mac attended launcher dry-run, still with no `say`, board claim, lock, or phone
command:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20260504T123151Z/summary.txt
result=DRY_RUN_COMPLETE
remote_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
remote_gate_gap_count=0
remote_probe_boot_status=pass
remote_probe_boot_policy=neutral_common_gki_no_force_usb_comm
remote_probe_boot_policy_status=pass
remote_probe_boot_force_usb_comm_capable=no
```

Latest no-device lane status:

```text
mustang_018_summary=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T123132Z/summary.txt
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
mustang_018_probe_boot_policy=neutral_common_gki_no_force_usb_comm
mustang_018_probe_boot_policy_status=pass
mustang_018_probe_boot_force_usb_comm_capable=no
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
next_p_mustang_action=wait_for_operator_then_claim_and_run_p_mustang_018
```

## Next

Porcelain is still not D6. The useful unattended work is complete for this
specific issue; the next phone action remains the prepared 018 attended run
only after the operator is awake and P-MUSTANG owns the board rows and
build-machine locks.
