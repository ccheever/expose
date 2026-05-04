# 20260504T123529Z P-MUSTANG 018 Force-Policy Negative Gate

Lane: `P-MUSTANG`
Status: ready; no phone run
Attention: no-device dry-run gate test

## Result

Added `P_MUSTANG_MODULE_BIND_AUDIT_018_OUTPUT_ROOT` to
`scripts/run-p-mustang-module-bind-audit-018.sh` so isolated dry-run tests can
exercise failure cases without replacing the real lane `latest` summary.

Using that isolated root, the old P-GREEN MAX77759 force-path boot image now
fails the P-MUSTANG 018 dry-run gate even when its SHA-256 matches:

```text
P_MUSTANG_MODULE_BIND_AUDIT_018_OUTPUT_ROOT=/tmp/p-mustang-018-force-policy-negative
PROBE_BOOT_IMAGE=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/boot.img
EXPECTED_PROBE_BOOT_SHA256=2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749
```

Negative summary:

```text
/tmp/p-mustang-018-force-policy-negative/20260504T123501Z/summary.txt
result=BLOCKED_GATES_INCOMPLETE
gate_gap_count=1
probe_boot_status=pass
probe_boot_policy=max77759_force_usb_comm_capable
probe_boot_policy_status=force_usb_comm_capable_blocked
probe_boot_force_usb_comm_capable=yes
probe_boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001 panic=30 tcpci_maxim.force_usb_comm_capable=1
```

The real P-MUSTANG output root was not clobbered by the negative test. After
the negative test, the normal neutral dry-run was refreshed:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T123519Z/summary.txt
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
gate_gap_count=0
probe_boot_status=pass
probe_boot_policy=neutral_common_gki_no_force_usb_comm
probe_boot_policy_status=pass
probe_boot_force_usb_comm_capable=no
```

## Next

This does not change Porcelain's D6 status. It only prevents the prepared 018
run from accidentally reverting to the already-reviewed negative MAX77759
force-path variable. The next phone action remains 018 only after operator
availability, board rows, and build-machine locks are assigned to `P-MUSTANG`.
