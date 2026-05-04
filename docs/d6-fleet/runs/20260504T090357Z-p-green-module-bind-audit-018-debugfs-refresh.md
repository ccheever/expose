# P-GREEN Module/Bind Audit 018 Debugfs Refresh

Time: 2026-05-04T09:03:57Z
Lane: P-GREEN
Attention: host-only build
Classification: refreshed read-only `init_boot` artifact, no phone command

## Purpose

Source review of Pixel `tcpm.c` showed that the TCPM state machine keeps a
debugfs log under `/sys/kernel/debug/usb/tcpm-*/log`. That log records the
source/sink state machine, mux role/orientation requests, and
`Setting usb_comm capable true/false`, while the prior 018 payload only kept
kmsg and sysfs snapshots. Because the Green MAX77759 force-path already
matched the no-downstream split, the next Green run should preserve that TCPM
log rather than try another role write.

## Artifact

Updated payload:
`src/phase0/nothing-builtin-init/payload/expose-pixel-module-bind-audit-018-readonly.rc`

Payload sha256:
`96dea9619657f166af0d9af7b26b25a5d6677519e42fc5a6f90ce357f6c8915f`

Current build output:
`/home/ccheever/expose-build/images/p-green-module-bind-audit-018-readonly/init_boot.img`

Current artifact hashes:

```text
bf1cd79a2fcc3a911540b00bd13a89223284811d9aa7bb1bb55fd2b69965495c  init_boot.img
0b41fd13ce35399c0df4ed26f53948e778bd44ac080ec6948cd3e5456553b35b  build.log
c96a543dda289057233101b96932a4a263568fa5b11865a2e2f5bec8b00dcbf3  work/root/init
01ad8c850f97b12d44b9a47d5b570631398a130a5725b5f95e7c7e502d9716eb  work/root/init.expose-stock
cbf2d4cb0819eaae93f571d78179e31103635e37cca2e856e3ca50434c5d5fa3  work/root/expose-tool
96dea9619657f166af0d9af7b26b25a5d6677519e42fc5a6f90ce357f6c8915f  work/root/expose-rc
e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66  work/root/expose-modules.load
a57b7125f34716f87ec207634d27d40fbee195d1ffb6c8801f97bb88aead8913  work/verify-info.txt
c837c6e07bc4c587f1f7e70ce8296623cfed2bdbed06f278d929910c372b6bf7  work/stock-init-boot-avb-info.txt
```

`SHA256SUMS` sha256:
`af1d23f2eb1622671dd044c10bab41e6c35c31417b7572c480a5850216ec561b`

The refreshed payload still performs no Type-C, role-switch, USB, charger,
rootfs, userdata, or metadata rootfs target mutation. It adds only read-only
debugfs capture:

- `/sys/kernel/debug/usb` listings at t+8 and t+28;
- `/sys/kernel/debug/usb/devices` at t+8 and t+28;
- bounded TCPM debug logs for likely MAX77759 path names at t+8 and t+28.

## Verification

Build verification still reports a valid Pixel init_boot wrapper:

```text
boot magic: ANDROID!
kernel_size: 0
ramdisk size: 4239789
os version: 16.0.0
os patch level: 2026-04
boot image header version: 4
```

The runner was updated to require the refreshed hashes. Build-machine dry-run:
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T090357Z/summary.txt`

Dry-run result:

```text
qualification_result=PASS_QUALIFICATION_SMOKE
probe_init_boot_status=pass
probe_boot_status=pass
stock_init_boot_status=pass
artifact_sha256s_status=pass
gate_gap_count=0
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
```

The reviewer now requires the retained debugfs files and reports:
`tcpm_debug_log_present`, `tcpm_debug_mux_host`,
`tcpm_debug_pd_traffic`, `tcpm_debug_usb_comm_false`,
`tcpm_debug_usb_comm_true`, and `usb_comm_true`.
It still fails cleanly against dry-run-only wrappers and a synthetic complete
evidence bundle returns `PASS_018_BIND_AUDIT_CLASSIFIED`.

## Gate

No phone execution is approved from this host-only refresh. The future run still
requires current P-GREEN board claims and filesystem locks for the build-machine
ADB/fastboot/USB resources plus `operator` and `powered-hub-keyboard`, then:

```text
EXPOSE_BUILD_ROOT=/home/ccheever/expose-build ./scripts/run-p-green-module-bind-audit-018.sh --execute --attended-hub-ack
```
