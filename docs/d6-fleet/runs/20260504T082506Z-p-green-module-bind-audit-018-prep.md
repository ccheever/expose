# P-GREEN Module/Bind Audit 018 Prep

Time: 2026-05-04T08:25:06Z
Revised: 2026-05-04T09:03:57Z
Lane: P-GREEN
Attention: host-only build
Classification: packaged read-only `init_boot` artifact, no phone command

## Purpose

Green's attended MAX77759 force-path handoff matched the P-MUSTANG 017 split:
host role, normal orientation, xHCI/root hubs, but no downstream HID/input and
no `usb_comm_true`. The next useful Pixel probe is therefore not another role
write. It needs retained evidence for why the stock-order charger/TCPCI/PMIC
module stack did not bind far enough to create `gcpm` or make MAX77759 report
USB communication capable.

This prep adds a read-only payload RC for that audit:

- payload:
  `src/phase0/nothing-builtin-init/payload/expose-pixel-module-bind-audit-018-readonly.rc`
- payload sha256:
  `96dea9619657f166af0d9af7b26b25a5d6677519e42fc5a6f90ce357f6c8915f`
- module list to pair with it:
  `scripts/pixel-10-pro-xl-stage0-google-charger-gcpm.modules.load`
- module-list sha256:
  `e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66`

No P-GREEN ADB, fastboot, flash, boot, restore, or physical hub command was
run for this prep.

## Build

Output directory:
`/home/ccheever/expose-build/images/p-green-module-bind-audit-018-readonly`

Built on `build-machine` from:
`/home/ccheever/projects/expose-p-green-rootfs-capsule-work`

Build shape:

```text
WRAPPER_MODE=expose-init-poll-no-handoff-with-build-prop
EXPOSE_INIT_STAGE0_SECONDS=180
EXPOSE_INIT_STAGE0_CONTROL_SECONDS=120
EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES=1
EXPOSE_INIT_MODULE_LOAD_SOURCE=scripts/pixel-10-pro-xl-stage0-google-charger-gcpm.modules.load
EXPOSE_INIT_MODULE_LOAD_PASSES=4
EXPOSE_INIT_ENABLE_STORAGE_PROBE=1
EXPOSE_INIT_ENABLE_UFS_DRIVER_DIAG=1
EXPOSE_INIT_ENABLE_CONTROL_PLANE=1
EXPOSE_INIT_ENABLE_DURABLE_EVIDENCE=1
EXPOSE_INIT_ENABLE_EXIT_BOOTLOADER=1
EXPOSE_INIT_ENABLE_PAYLOAD=1
EXPOSE_INIT_PAYLOAD_RC_SOURCE=src/phase0/nothing-builtin-init/payload/expose-pixel-module-bind-audit-018-readonly.rc
```

Artifact hashes:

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

Paired future run inputs:

- source-backed MAX77759 `boot.img` sha256:
  `2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749`
- stock restore `init_boot.img` sha256:
  `65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7`
- supplemental module copy list sha256:
  `5f94a46c68ecae57792febb21e654984d845300eb8d9117e3b618bcfaa829578`

Verification:

```text
boot magic: ANDROID!
kernel_size: 0
ramdisk size: 4239789
os version: 16.0.0
os patch level: 2026-04
boot image header version: 4
```

The stock `init_boot` AVB footer properties were retained:

```text
Partition Name:        init_boot
Rollback Index:        1775347200
Prop: com.android.build.init_boot.os_version -> '16'
Prop: com.android.build.init_boot.fingerprint -> 'google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys'
Prop: com.android.build.init_boot.security_patch -> '2026-04-05'
```

## Audit Shape

The payload writes only retained metadata evidence under
`/expose-metadata/aconfig/expose-pixel-d4-018-*.txt`; it performs no Type-C,
USB role, DWC3, xHCI, charger, rootfs, userdata, or metadata rootfs target
mutation.

It captures:

- `/proc/modules`, `/sys/module`, `/sys/bus`, and `/sys/class`;
- platform/SPMI/I2C driver and device directories;
- charger/PMIC/TCPCI/role-switch/DWC3/xHCI driver bind directories;
- `gcpm`, `usb`, TCPM, Type-C, partner, USB-role, DWC3, xHCI, HID, and input
  state at t+8 and t+28;
- TCPM debugfs logs from `/sys/kernel/debug/usb/tcpm-*/log` at t+8 and t+28,
  including mux role/orientation and `usb_comm capable` transitions when the
  MAX77759 TCPM path exposes them;
- driver symlink targets for `c450`, `c400`, xHCI, TCPM, and power supplies;
- bounded kmsg greps for module/probe/defer/fail, `gcpm`, `google_charger`,
  `usb_psy`, `power_supply`, Type-C/TCPM/TCPCI/MAX77759, `usb_comm`, role,
  DWC3, xHCI, and HID terms.

## Future Run Gate

This artifact is not queued for phone execution unless the board grants a fresh
P-GREEN resource claim and lock alignment first.

Runner:
`scripts/run-p-green-module-bind-audit-018.sh`

Current build-machine dry-run:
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

The runner records board and filesystem-lock lanes before execution. It also
requires non-expired board claims so an old build-machine worktree board cannot
authorize a phone run. A guarded `--execute --attended-hub-ack` preflight was
run only far enough to verify that guard; it stopped before any `adb` or
`fastboot` device command because the current board claims `operator` for
N-CLEAR:

```text
result=BLOCKED_BOARD_CLAIM_NOT_P_GREEN
blocked_resource=operator
blocked_expected_lane=P-GREEN
blocked_actual_lane=N-CLEAR
ERROR: --execute requires board claim operator -> P-GREEN; got 'N-CLEAR'.
exit_code=2
```

Future run requirements:

- `build-machine-adb-server`
- `build-machine-fastboot`
- `build-machine-usb-p-green`
- `powered-hub-keyboard` and `operator` if the run observes the hub path
- optional metadata-evidence lock if the board treats `/metadata/aconfig`
  retained diagnostics as destructive

Proof signal: `gcpm` and the charger/TCPCI/PMIC driver bind state are present
and coherent, or the kmsg/bind inventory identifies the missing deferred probe
or missing supplier that explains the no-`usb_comm_true` split.

Disproof signal: the full module/bind chain is present and stable, but the
same no-downstream/no-HID/no-`usb_comm_true` split remains, which moves the
next candidate away from module/probe binding.
