# Pixel 10 Pro XL Stage0 Portability M2 Notes

Date: 2026-04-28

Related: LLP 0116, LLP 0108, LLP 0114, docs/pixel-10-pro-xl-stage0-portability-m1-notes.md

## Summary

This records the first LLP 0116 M2 build-machine artifact: a Pixel 10 Pro XL CP1A `boot.img` that embeds `/expose-init` through `CONFIG_INITRAMFS_SOURCE` in the public Android common/GKI kernel baseline.

This is explicitly a **common/GKI comparison artifact**, not a proven Pixel 10 Pro XL / Tensor G5 production-device kernel. As of this pass, public searches still have not found a `mustang` / `laguna` device manifest or device-kernel source tree.

## Builder

The repo now has:

```bash
scripts/build-pixel-10-pro-xl-builtin-initramfs-boot-probe.sh
```

The builder:

1. Compiles the existing native `/expose-init` source as a static AArch64 binary.
2. Assembles a minimal built-in initramfs root containing `/expose-init`.
3. Creates a Kleaf defconfig fragment that sets:
   - `CONFIG_BLK_DEV_INITRD=y`
   - `CONFIG_INITRAMFS_SOURCE="<initramfs root>"`
   - `CONFIG_INITRAMFS_ROOT_UID=0`
   - `CONFIG_INITRAMFS_ROOT_GID=0`
4. Runs a stamped `//common:kernel_aarch64_dist` build with `BUILD_NUMBER=14739656` and `--defconfig_fragment=<generated fragment>`.
5. Replaces the CP1A stock `boot.img` kernel payload with the generated `Image.lz4`.
6. Appends `rdinit=/expose-init init=/expose-init expose.probe=<tag> panic=30` to the boot cmdline.
7. Restores the stock boot AVB hash footer metadata: partition name, size, rollback index, salt, and `com.android.build.boot.*` properties.
8. Runs `scripts/inspect-android-boot-kernel.sh` on the final image and records a manifest.

The script adds `$EXPOSE_BUILD_ROOT/tools` to `PATH` before invoking Bazel so Kleaf can find the local `repo` tool. Without that, `--config=stamp` loses SCM metadata and produces a non-stock-like release string such as `6.6.102-android15-8-4k`.

## Artifact

The corrected artifact was built on `build-machine` at:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/pixel10xl-common-gki-builtin-initramfs-001
```

Key files:

- `boot.img`
- `boot.img.sha256`
- `manifest.txt`
- `inputs.txt`
- `build.log`
- `kleaf-build.log`
- `builtin-initramfs.manifest`
- `kernel-inspection-summary.txt`
- `kernel-inspection/kernel-config-selected.txt`
- `kleaf-dist/Image`
- `kleaf-dist/Image.lz4`
- `kleaf-dist/gki-info.txt`

Final `boot.img`:

- size: `67108864`
- SHA256: `38ee142ef6b41f0451727d3748b4a517a65bec25333f12d577d3270f1a536218`
- boot header version: `4`
- kernel compression: `lz4-legacy`
- kernel payload size: `17523666`
- decompressed kernel size: `36928000`

Replacement kernel:

- release: `6.6.102-android15-8-g6eb5b2a8c46b-ab14739656-4k`
- `Image.lz4` SHA256: `7d49bff24f4edde6cb1b5166f140277fb4cea3dc1f0608ba788d2fc6ed87ce00`
- Linux version timestamp: `Mon Jan 19 02:06:09 UTC 2026`

The final image preserves the stock boot footer properties:

- `com.android.build.boot.os_version=16`
- `com.android.build.boot.fingerprint=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`
- `com.android.build.boot.security_patch=2026-04-05`

## Built-In Initramfs Evidence

The final `boot.img` inspection reported embedded IKCONFIG and confirmed:

```text
CONFIG_BLK_DEV_INITRD=y
CONFIG_INITRAMFS_SOURCE="/home/ccheever/expose-build/initramfs/pixel-10-pro-xl-pixel10xl-common-gki-builtin-initramfs-001/root"
CONFIG_INITRAMFS_ROOT_UID=0
CONFIG_INITRAMFS_ROOT_GID=0
CONFIG_INITRAMFS_COMPRESSION_GZIP=y
```

The final boot cmdline recorded in the manifest appends:

```text
rdinit=/expose-init init=/expose-init expose.probe=pixel10xl-common-gki-builtin-initramfs-001 panic=30
```

Expected same-boot evidence, if this is run with transient `fastboot boot`, is:

- `/proc/version` shows `6.6.102-android15-8-g6eb5b2a8c46b-ab14739656-4k`
- `/proc/cmdline` includes `rdinit=/expose-init init=/expose-init`
- logcat contains `EXPOSE-BUILTIN-NATIVE-INIT` entry and handoff markers
- Android returns to `sys.boot_completed=1` with the stock CP1A fingerprint

## Phone-Side Run Results

Two transient `fastboot boot` runs were executed on the Pixel 10 Pro XL (`58160DLCQ001ZL`) from `build-machine`.

The first run used `pixel10xl-common-gki-builtin-initramfs-001/boot.img`:

- `fastboot boot` accepted the image: send `OKAY`, boot `OKAY`
- Android returned under the replacement common/GKI kernel
- post-boot evidence bundle: `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260428T235029Z`
- `sys.boot_completed=1`
- `/proc/version` reported `6.6.102-android15-8-g6eb5b2a8c46b-ab14739656-4k`
- `/proc/cmdline` included `rdinit=/expose-init init=/expose-init expose.probe=pixel10xl-common-gki-builtin-initramfs-001 panic=30`
- no `EXPOSE-BUILTIN-NATIVE-INIT` markers were found in same-boot logcat

The second run used a marker-strengthened artifact:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002/boot.img
```

Key inputs:

- SHA256: `38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3`
- `NATIVE_INIT_STAGE0_POLL_HANDOFF=1`
- `NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1`
- `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`
- `STAGE0_DWELL_SECONDS=3`

Run result:

- `fastboot boot` accepted the image: send `OKAY`, boot `OKAY`
- Android returned under the replacement common/GKI kernel
- post-boot evidence bundle: `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260428T235953Z`
- `sys.boot_completed=1`
- stock fingerprint remained `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`
- `/proc/version` again reported the replacement source-built common/GKI kernel
- `/proc/cmdline` included `rdinit=/expose-init init=/expose-init expose.probe=pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002 panic=30`
- `logcat-builtin-initramfs.txt` and `logcat-last-builtin-initramfs.txt` were empty
- `adb logcat -L -b all -d` returned `logcat: Logcat read failure: No such file or directory`, so Pixel did not expose a useful pmsg/last-log channel through unprivileged logcat in this run

These runs are **not P1 success**. They prove that the Pixel accepts and boots the transient source-built common/GKI kernel and returns cleanly to stock Android, but they do not prove native `/expose-init` ran as PID 1.

The likely next technical frontier is Pixel first-stage ramdisk selection, not generic boot-image repacking. Stock `vendor_boot` / `init_boot` bootconfig contributes `init=/init`, and the current `boot.img` cmdline append plus built-in `CONFIG_INITRAMFS_SOURCE` has not produced observable `/expose-init` entry. The next artifact should inspect the stock `init_boot` / vendor ramdisk path and test an entrypoint strategy that works with Pixel's first-stage init contract rather than relying only on `rdinit=/expose-init`.

### Combined common/GKI + init_boot wrapper run

The next run combined the source-built common/GKI `boot.img` with the already-proven Pixel `init_boot` wrapper path. The repo now has:

```bash
scripts/run-pixel-10-pro-xl-common-gki-init-boot-wrapper-probe.sh
```

That runner:

1. Builds a footer-aware `init_boot` wrapper image from the CP1A stock `init_boot.img`.
2. Uses `WRAPPER_MODE=linger-native-elf-ps-with-build-prop`.
3. Flashes the wrapper image to the active `init_boot_b` slot without a normal reboot.
4. Boots the source-built common/GKI `boot.img` via transient `fastboot boot`.
5. Captures early and post-boot evidence.
6. Restores the stock `init_boot_b` image and confirms the stock bootimage property returns.

Run summary:

- summary: `/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T000947Z.summary.txt`
- source boot image SHA256: `38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3`
- wrapper init_boot SHA256: `fa0d7f68cf776bfddad0d1e264d9344360de8ea7ebd542ec924f4d1497324617`
- stock init_boot SHA256: `65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7`
- active slot: `b`
- flashed partition: `init_boot_b`
- early evidence: `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T001027Z`
- late evidence: `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T001052Z`

Key result:

- `fastboot boot` accepted the source-built common/GKI boot image.
- `/proc/cmdline` contained `expose.probe=pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002`, proving the transient boot image was active for the run.
- `ro.bootimage.build.id` was `CP1A.260405.116`, proving the wrapper `init_boot` ramdisk property was active.
- `expose-native-linger` was visible as PID `148`, parent PID `1`, in both early and late evidence.
- late evidence reached `sys.boot_completed=1`.
- stock fingerprint remained `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`.
- stock `init_boot_b` was restored; after restore, `ro.bootimage.build.id` returned to `CP1A.260405.005`, and live `/proc/cmdline` no longer contained the `expose.probe` append.

This is the first combined proof that Pixel can run a project-controlled native first-stage helper from `init_boot` while also booting the source-built common/GKI kernel and returning to stock Android. It still is not a self-contained Expose OS boot: the native helper is a bounded linger process, not the full stage0 control plane, and the path uses a temporary persistent `init_boot` flash because Pixel has no known transient `init_boot` transport equivalent to `fastboot boot`.

### Real expose-init PID 1 init_boot handoff run

The next run used the same combined source-built common/GKI `boot.img` plus temporary `init_boot` wrapper strategy, but replaced the native-linger helper with the real shared stage0 binary:

```bash
WRAPPER_MODE=expose-init-poll-handoff-with-build-prop
```

In this mode, `scripts/build-pixel-10-pro-xl-init-boot-probe-image.sh` compiles `src/phase0/nothing-builtin-init/expose-init.c` as a static AArch64 binary, moves stock `/init` to `/init.expose-stock` in the probe ramdisk, installs `expose-init` as `/init`, and compiles the handoff target as:

```text
EXPOSE_STOCK_INIT_PATH=/init.expose-stock
EXPOSE_STOCK_INIT_ARG0=/init
```

Run summary:

- summary: `/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T001859Z.summary.txt`
- source boot image SHA256: `38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3`
- probe init_boot SHA256: `5faf74c7559973c3a0572f480b67821e0eecc2398c82aa64d222135d5846a247`
- stock init_boot SHA256: `65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7`
- wrapper mode: `expose-init-poll-handoff-with-build-prop`
- stage0 mode: `poll_handoff`
- stage0 dwell: `3` seconds
- pmsg evidence: enabled
- explicit `/dev`: enabled
- handoff target: `/init.expose-stock`
- ramdisk marker: `ro.bootimage.build.id=CP1A.260405.117`
- active slot: `b`
- flashed partition: `init_boot_b`
- early evidence: `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T001948Z`
- late evidence: `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T002008Z`

Key result:

- `fastboot boot` accepted the source-built common/GKI boot image.
- `/proc/cmdline` in both evidence bundles contained `expose.probe=pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002`, proving the transient source-built common/GKI boot image was active for the run.
- `ro.bootimage.build.id` during the run was `CP1A.260405.117`, proving the probe `init_boot` ramdisk was active.
- late evidence reached `sys.boot_completed=1`.
- stock fingerprint remained `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`.
- no persistent `expose-init` process was expected or found after handoff; unlike the linger helper, this binary execs stock init.
- stock `init_boot_b` was restored; after restore, `ro.bootimage.build.id` returned to `CP1A.260405.005`, and live `/proc/cmdline` no longer contained the `expose.probe` append.

Logcat still did not retain useful stage0 markers. `logcat-builtin-initramfs.txt` and `logcat-last-builtin-initramfs.txt` stayed empty, and `logcat -L` still returned only `logcat: Logcat read failure: No such file or directory`. The proof for this run is therefore structural plus behavioral: the probe ramdisk's `/init` was the real `expose-init`, stock init existed only at `/init.expose-stock`, Android booted cleanly, and the runner restored the stock `init_boot` image afterward.

This is stronger than the native-linger result. Pixel has now run the real shared stage0 native binary as PID 1 through `init_boot` while the source-built common/GKI kernel was active. It is still not the original built-in-initramfs P1 proof, and it is not a self-contained Expose OS boot: it depends on a temporary `init_boot` flash and immediately hands off to stock Android.

### Storage/control flag smoke test

The next run kept the same real `expose-init` PID 1 `init_boot` wrapper path and enabled the first Tensor storage/control-plane flags:

```text
EXPOSE_INIT_ENABLE_INSPECT_BY_NAME=1
EXPOSE_INIT_ENABLE_STORAGE_PROBE=1
EXPOSE_INIT_ENABLE_CONTROL_PLANE=1
EXPOSE_INIT_STAGE0_CONTROL_SECONDS=4
```

Run summary:

- summary: `/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T002946Z.summary.txt`
- source boot image SHA256: `38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3`
- probe init_boot SHA256: `b11167bac466eccafe3097dad0d95d512fd9bf44ce42c3c8264ebb2c0e372c03`
- stock init_boot SHA256: `65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7`
- wrapper mode: `expose-init-poll-handoff-with-build-prop`
- stage0 dwell: `3` seconds
- inspect by-name: enabled
- storage probe: enabled
- control plane: enabled
- control loop: `4` seconds
- ramdisk marker: `ro.bootimage.build.id=CP1A.260405.118`
- active slot: `b`
- flashed partition: `init_boot_b`
- early evidence: `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T003039Z`
- late evidence: `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T003055Z`

Key result:

- `fastboot boot` accepted the source-built common/GKI boot image.
- `/proc/cmdline` in both evidence bundles contained `expose.probe=pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002`, proving the transient source-built common/GKI boot image was active for the run.
- `ro.bootimage.build.id` during the run was `CP1A.260405.118`, proving the storage/control probe `init_boot` ramdisk was active.
- late evidence reached `sys.boot_completed=1`.
- stock fingerprint remained `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`.
- stock `init_boot_b` was restored; after restore, `ro.bootimage.build.id` returned to `CP1A.260405.005`, `sys.boot_completed=1`, and live `/proc/cmdline` no longer contained the `expose.probe` append.

This run proves that enabling the Pixel storage/control flags does not break handoff or restore in the `init_boot` lane. It does **not** prove Tensor storage/control behavior. The target process was not observable after handoff, `logcat-builtin-initramfs.txt` and `logcat-last-builtin-initramfs.txt` stayed empty, and the stage0 event stream still did not survive into the unprivileged evidence bundle. Without a durable stage0 evidence channel, the Pixel path cannot yet distinguish "storage/control ran and returned cleanly" from "storage/control was skipped because early by-name state was missing."

### Runtime build.prop evidence channel

The next step added a Pixel-specific runtime evidence channel to the same
`expose-init` `init_boot` lane:

```text
EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER=1
EXPOSE_INIT_BOOT_PROP_MARKER_PATH=/system/etc/ramdisk/build.prop
EXPOSE_INIT_BOOT_PROP_MARKER_KEY=ro.bootimage.build.uuid
EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX=ro.bootimage.expose
```

`expose-init` rewrites the ramdisk `ro.bootimage.build.uuid` value before
handoff and appends detailed `ro.bootimage.expose.*` properties. Stock init then
loads those ramdisk build properties into normal Android, giving the post-boot
evidence bundle a durable stage0 summary.

Two runs validated the channel:

- 3-second poll run:
  `/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T010913Z.summary.txt`
  with probe `init_boot` SHA256
  `3332e418bda1da69ba0fab40ea9feb62755fddd27878106f0da7059eca6184bb`.
- 10-second poll run:
  `/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T011216Z.summary.txt`
  with probe `init_boot` SHA256
  `429033c0cd6ebfe0a2e716ef4c2896e342bbeaa71cb0754bac1447de11a21391`.

Both runs reached Android under the source-built common/GKI boot image, preserved
the probe `init_boot` control property, and restored stock `init_boot_b`
afterward. After restore, `ro.bootimage.build.id` returned to
`CP1A.260405.005`, `ro.bootimage.build.uuid` returned to the stock UUID, and
`ro.bootimage.expose.stage0` was absent.

The durable marker values were:

```text
ro.bootimage.build.uuid=expose-v1-by0-st0-ct0-md-1
ro.bootimage.expose.stage0=1
ro.bootimage.expose.mode=poll_handoff
ro.bootimage.expose.sysblk=32
ro.bootimage.expose.devblk=33
ro.bootimage.expose.byname=0
ro.bootimage.expose.bynameseen=0
ro.bootimage.expose.storage=0
ro.bootimage.expose.control=0
ro.bootimage.expose.metadata=-1
```

The 10-second run changed only `ro.bootimage.expose.poll` from `3` to `10`.

This resolves the ambiguity from the prior storage/control smoke test. The real
stage0 binary ran and published runtime facts, but Tensor by-name storage was
not present in either the 3-second or 10-second pre-handoff window. The storage
probe and control plane were therefore skipped. The next Pixel storage frontier
is early-storage/by-name discovery or synthesis, not a deeper control-plane run
with the current substrate.

### Sysfs partition diagnostic

The next probe extended the runtime `build.prop` marker with the explicit
`/dev` synthesis scan state:

- summary:
  `/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T012851Z.summary.txt`
- probe `init_boot`:
  `/home/ccheever/expose-build/images/pixel-10-pro-xl-expose-init-sysfs-partition-marker-probe.img`
- probe `init_boot` SHA256:
  `cd91f50df120129233b9e1da9772e800c5fd0a854c134b291fa7c9ee79edb227`
- early evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T013028Z`
- late evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T013038Z`

Both evidence bundles reached `sys.boot_completed=1` under the source-built
common/GKI boot image and preserved the probe `init_boot` property
`ro.bootimage.build.id=CP1A.260405.124`. Stock `init_boot_b` was restored
afterward and `ro.bootimage.build.uuid` returned to the stock UUID.

The durable marker values were:

```text
ro.bootimage.build.uuid=expose-v2-by0-pn0-sp0-up0-st0-ct0-md-1
ro.bootimage.expose.explnodes=32
ro.bootimage.expose.explby=0
ro.bootimage.expose.explfail=0
ro.bootimage.expose.syspart=0
ro.bootimage.expose.uevpart=0
ro.bootimage.expose.partname=0
ro.bootimage.expose.partnames=-
```

This makes the current storage boundary concrete: stage0 can create block nodes
from `/sys/class/block` without failures, but the visible sysfs block set has no
partition entries, no partition uevents, and no `PARTNAME=` metadata in the
10-second pre-handoff window. By-name synthesis cannot work until Pixel stage0
can see partition metadata or trigger the same storage initialization that stock
first-stage init eventually relies on.

### Block-parent diagnostic

The follow-up probe extended the runtime `build.prop` marker with block-device
samples and virtual-vs-real parent counts:

- summary:
  `/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T013955Z.summary.txt`
- probe `init_boot`:
  `/home/ccheever/expose-build/images/pixel-10-pro-xl-expose-init-block-parent-marker-probe.img`
- probe `init_boot` SHA256:
  `c91e97176aa121629e6139ba083cd986ca96b80361a049f1a0732638db0b9072`
- early evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T014131Z`
- late evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T014141Z`

Both evidence bundles reached `sys.boot_completed=1` under the source-built
common/GKI boot image and preserved the probe `init_boot` property
`ro.bootimage.build.id=CP1A.260405.125`. Stock `init_boot_b` was restored
afterward: postrestore Android reported `ro.bootimage.build.id=CP1A.260405.005`,
the stock `ro.bootimage.build.uuid`, and no `ro.bootimage.expose.stage0`.

The durable marker values were:

```text
ro.bootimage.build.uuid=expose-v3-by0-pn0-sp0-up0-vb32-rb0-st0-ct0-md-1
ro.bootimage.expose.explnodes=32
ro.bootimage.expose.explfail=0
ro.bootimage.expose.virtblk=32
ro.bootimage.expose.realblk=0
ro.bootimage.expose.blocks=loop1,ram2,ram0,loop8,ram9,loop15,loop6,ram14
ro.bootimage.expose.blkparents=loop1@virtual,ram2@virtual,ram0@virtual,loop8@virtual,ram9@virtual,loop15@virtual,loop6@virtual
ro.bootimage.expose.syspart=0
ro.bootimage.expose.uevpart=0
ro.bootimage.expose.partname=0
ro.bootimage.expose.partnames=-
```

This rules out a simple partition-rescan next step. The stage0 block set is not
real storage without partitions; it is entirely virtual block devices before
stock first-stage init runs. The next useful Pixel storage step is to inventory
the Pixel `vendor_boot` ramdisk module and first-stage init storage setup, then
define the smallest probe that loads or triggers the missing real-storage path
before rechecking `/sys/class/block`.

### UFS module-loading diagnostic

The next step inventoried the CP1A stock Pixel ramdisk storage setup:

- `vendor_boot.img` bootconfig includes `androidboot.boot_devices=3c400000.ufs`
  and `androidboot.load_modules_parallel=true`.
- `first_stage_ramdisk/system/etc/fstab.laguna` points first-stage block paths
  at `/dev/block/platform/3c400000.ufs/by-name/...`.
- `vendor_kernel_boot.img` contains the kernel module ramdisk. Its
  `lib/modules/modules.load` includes `ufs.ko`, and `modinfo ufs.ko` reports
  the `google,ufshc` device-tree alias.

The minimal UFS dependency closure from `modules.dep` is now recorded in:

```bash
scripts/pixel-10-pro-xl-stage0-ufs.modules.load
```

The list is:

```text
trusty-core.ko
trusty-ipc.ko
goog-mba-cpm-iface.ko
gsa.ko
gs_domain_idle.ko
systrace.ko
sbb-mux.ko
da9188-core.ko
google_ip_idle_notifier.ko
ufs.ko
```

The Pixel init_boot builder and common/GKI runner now accept:

```text
EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES=1
EXPOSE_INIT_MODULE_LOAD_SOURCE=scripts/pixel-10-pro-xl-stage0-ufs.modules.load
EXPOSE_INIT_MODULE_LOAD_LIST_PATH=/expose-modules.load
EXPOSE_INIT_MODULE_BASE_DIR=/lib/modules
EXPOSE_INIT_MODULE_LOAD_PASSES=3
```

The follow-up hardware run used those settings:

- summary:
  `/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T015718Z.summary.txt`
- probe `init_boot`:
  `/home/ccheever/expose-build/images/pixel-10-pro-xl-expose-init-ufs-module-marker-v4-probe.img`
- probe `init_boot` SHA256:
  `1519b8989a68e2f9513e82b0822c234e1182254400dab11394ad80b6e41d7b95`
- early evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T015854Z`
- late evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T015904Z`

The probe reached Android under the source-built common/GKI boot image,
published the probe `init_boot` marker `ro.bootimage.build.id=CP1A.260405.127`,
and restored stock `init_boot_b` afterward. Post-restore Android reported
`sys.boot_completed=1`, `ro.bootimage.build.id=CP1A.260405.005`, stock
`ro.bootimage.build.uuid`, and no `ro.bootimage.expose.stage0`.

The durable marker values were:

```text
ro.bootimage.build.uuid=expose-v4-by0-pn0-sp0-up0-vb32-rb0-ml9-mf0-st0-ct0-md-1
ro.bootimage.expose.modreq=10
ro.bootimage.expose.modload=9
ro.bootimage.expose.modexist=1
ro.bootimage.expose.modfail=0
ro.bootimage.expose.modskip=0
ro.bootimage.expose.virtblk=32
ro.bootimage.expose.realblk=0
ro.bootimage.expose.blocks=loop1,ram2,ram0,loop8,ram9,loop15,loop6,ram14
ro.bootimage.expose.blkparents=loop1@virtual,ram2@virtual,ram0@virtual,loop8@virtual,ram9@virtual,loop15@virtual,loop6@virtual
```

This closes the first module-loading branch. The minimal Pixel UFS dependency
chain loads cleanly enough to report `modfail=0`, but it still does not create a
real block parent before stock first-stage init. The next diagnostic should stop
looking only at `/sys/class/block` and instead publish UFS platform/driver state:
whether `/sys/bus/platform/devices/3c400000.ufs` exists, whether the UFS driver
is registered and bound, and whether kmsg shows probe deferral or missing
resources.

## Run Command

The manifest records the suggested transient boot command:

```bash
EXPECTED_FASTBOOT_PRODUCT=mustang \
  /home/ccheever/projects/expose/scripts/fastboot-boot-pixel-10-pro-xl-probe.sh \
  /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/pixel10xl-common-gki-builtin-initramfs-001/boot.img
```

If Android returns, capture evidence with:

```bash
PROBE_LABEL=pixel10xl-common-gki-builtin-initramfs-001 \
PROBE_BOOT_IMAGE=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/pixel10xl-common-gki-builtin-initramfs-001/boot.img \
  /home/ccheever/projects/expose/scripts/collect-pixel-10-pro-xl-probe-evidence.sh
```

## Risk Read

This artifact is structurally valid as a transient `fastboot boot` probe:

- no persistent partition write is part of the artifact
- the stock `boot.img` size and boot AVB footer metadata are preserved
- the kernel release string matches the CP1A stock common/GKI release string
- IKCONFIG proves `CONFIG_INITRAMFS_SOURCE` is set
- the manifest clearly labels the source limitation

The first phone-side risk has been retired: `mustang` will transiently boot this public common/GKI comparison kernel and return to Android. The next risk has also been reduced: Pixel can run the real shared stage0 native binary as PID 1 through the `init_boot` lane and hand off to stock Android. Durable markers now show that this lane runs before any real Tensor storage block parent is visible, so the remaining storage question is Pixel first-stage/vendor-ramdisk storage bring-up rather than generic by-name synthesis.
