# P-GREEN Module/Bind Audit 018 Regmap Refresh

Time: 2026-05-04T09:20:29Z
Lane: P-GREEN
Attention: host-only build
Classification: refreshed read-only `init_boot` artifact, no phone command

## Purpose

Source review confirmed that the MAX77759 TCPCI driver uses a regmap covering
`0x00..0x95`; the vendor USB data-switch register is `0x93`. The 018 payload
now preserves regmap debugfs metadata for likely MAX77759 TCPC path names, but
does not dump `registers`. Dumping `registers` would read live TCPC hardware
through debugfs, which is more intrusive than this read-only bind audit needs.

The payload still performs no Type-C, role-switch, USB, charger, rootfs,
userdata, or metadata-rootfs target mutation.

## Artifact

Updated payload:
`src/phase0/nothing-builtin-init/payload/expose-pixel-module-bind-audit-018-readonly.rc`

Payload sha256:
`adbf9aee168de9ab404e7f1375c597f2daf0cde62cffa3d77a362566f4584e11`

Build output:
`/home/ccheever/expose-build/images/p-green-module-bind-audit-018-readonly/init_boot.img`

Artifact hashes:

```text
2cbc3573bb05594d8c0fc1dd4b1ad52c10478d5271830d0c919f470800a010a4  init_boot.img
0b41fd13ce35399c0df4ed26f53948e778bd44ac080ec6948cd3e5456553b35b  build.log
6f2dd403fe33364c5db9a2fcd882d66a61032cb35701bec1b484da160ee16a04  work/root/init
01ad8c850f97b12d44b9a47d5b570631398a130a5725b5f95e7c7e502d9716eb  work/root/init.expose-stock
cbf2d4cb0819eaae93f571d78179e31103635e37cca2e856e3ca50434c5d5fa3  work/root/expose-tool
adbf9aee168de9ab404e7f1375c597f2daf0cde62cffa3d77a362566f4584e11  work/root/expose-rc
e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66  work/root/expose-modules.load
729b6a468fa26c2db375d6160874ec8ef0e01972e1093395857b8e2229fbbcb1  work/verify-info.txt
c837c6e07bc4c587f1f7e70ce8296623cfed2bdbed06f278d929910c372b6bf7  work/stock-init-boot-avb-info.txt
```

`SHA256SUMS` sha256:
`10c4c2ad4520f77a3fc2a0b417bb4dd89ce35b2ce9cb2b9d117d160323d04a09`

## Verification

Build verification still reports a valid Pixel init_boot wrapper:

```text
boot magic: ANDROID!
kernel_size: 0
ramdisk size: 4240515
os version: 16.0.0
os patch level: 2026-04
boot image header version: 4
```

The stock AVB footer properties remain:

```text
Partition Name: init_boot
Rollback Index: 1775347200
Prop: com.android.build.init_boot.os_version -> '16'
Prop: com.android.build.init_boot.fingerprint -> 'google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys'
Prop: com.android.build.init_boot.security_patch -> '2026-04-05'
```

Build-machine dry-run after the execute-gate safety refresh:
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T093552Z/summary.txt`

Dry-run result:

```text
board_pixel-destructive-write_lane=-
lock_pixel-destructive-write_lane=missing
qualification_result=PASS_QUALIFICATION_SMOKE
probe_init_boot_status=pass
probe_boot_status=pass
stock_init_boot_status=pass
artifact_sha256s_status=pass
gate_gap_count=0
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
```

Reviewer checks:

- Dry-run-only wrapper still fails as `FAIL_REVIEW_GAPS`, with
  `pass_count=5` and `gap_count=3`.
- A synthetic complete retained-evidence fixture returns
  `PASS_018_BIND_AUDIT_CLASSIFIED`, with `pass_count=63`, `gap_count=0`,
  `tcpc_regmap_present=yes`, and `tcpc_regmap_range_0_95=yes`.

## Gate

No phone execution is approved from this host-only refresh. The future run still
requires current P-GREEN board claims for build-machine ADB/fastboot/USB,
`operator`, `powered-hub-keyboard`, and `pixel-destructive-write`, plus the
matching build-machine shared locks for build-machine ADB/fastboot/USB and
`pixel-destructive-write`, then:

```text
EXPOSE_BUILD_ROOT=/home/ccheever/expose-build ./scripts/run-p-green-module-bind-audit-018.sh --execute --attended-hub-ack
```

## Operator Timing For Future Execute

The 018 payload takes retained snapshots after an 8 second settle and again
after a 20 second wait. To make those snapshots meaningful:

1. Start with Green on the build-machine direct USB cable for stock ADB
   preflight, bootloader entry, the temporary active-slot `init_boot` flash,
   and `fastboot boot`.
2. The P-GREEN agent should watch the run summary for
   `fastboot_boot_probe_begin=1` and use `say` when the move is needed. On that
   prompt, move Green promptly from the build-machine cable to the powered
   keyboard hub and leave it there for the payload window.
3. No keyboard typing is required for 018. Observe only whether the display,
   hub, or keyboard LEDs change.
4. Move Green back to the build-machine cable only when the P-GREEN agent asks
   for restore/recovery. Use Power+Volume Down only if the agent explicitly
   asks after the automatic fastboot-return/stock-restore path fails.
