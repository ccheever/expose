# 20260504T123913Z P-MUSTANG Watchers 018 Boot Policy

Lane: `P-MUSTANG`
Status: ready; no phone run
Attention: no-device watcher verification

## Result

The P-MUSTANG watchers now carry the 018 neutral boot-policy fields surfaced by
`scripts/check-p-mustang-lane-status.sh`:

```text
mustang_018_probe_boot_status=pass
mustang_018_probe_boot_policy=neutral_common_gki_no_force_usb_comm
mustang_018_probe_boot_policy_status=pass
mustang_018_probe_boot_force_usb_comm_capable=no
```

These fields are written into live `progress.txt`, final summaries, and
status-change command environments for both:

- `scripts/watch-p-mustang-build-machine-status.sh`
- `scripts/watch-p-mustang-lane-status.sh`

## Verification

Mac-side SSH watcher, no `--check-device`, no `say`, one iteration:

```text
/tmp/p-mustang-watch-boot-policy-fields-local/20260504T123802Z/progress.txt
mustang_018_probe_boot_status=pass
mustang_018_probe_boot_policy=neutral_common_gki_no_force_usb_comm
mustang_018_probe_boot_policy_status=pass
mustang_018_probe_boot_force_usb_comm_capable=no

/tmp/p-mustang-watch-boot-policy-fields-local/20260504T123802Z/summary.txt
final_mustang_018_probe_boot_status=pass
final_mustang_018_probe_boot_policy=neutral_common_gki_no_force_usb_comm
final_mustang_018_probe_boot_policy_status=pass
final_mustang_018_probe_boot_force_usb_comm_capable=no
exit_status=3
```

Build-machine-local watcher, no `--check-device`, no `say`, one iteration:

```text
/tmp/p-mustang-watch-boot-policy-fields-remote-2/20260504T123846Z/progress.txt
mustang_018_probe_boot_status=pass
mustang_018_probe_boot_policy=neutral_common_gki_no_force_usb_comm
mustang_018_probe_boot_policy_status=pass
mustang_018_probe_boot_force_usb_comm_capable=no

/tmp/p-mustang-watch-boot-policy-fields-remote-2/20260504T123846Z/summary.txt
final_mustang_018_probe_boot_status=pass
final_mustang_018_probe_boot_policy=neutral_common_gki_no_force_usb_comm
final_mustang_018_probe_boot_policy_status=pass
final_mustang_018_probe_boot_force_usb_comm_capable=no
exit_status=3
```

Exit status `3` is the expected timeout-at-baseline status:
`BLOCKED_OPERATOR_UNAVAILABLE_018_READY`.

## Next

No Porcelain phone command was run. The next phone action remains the prepared
018 attended run after the operator is present and P-MUSTANG owns the required
board rows and build-machine locks.
