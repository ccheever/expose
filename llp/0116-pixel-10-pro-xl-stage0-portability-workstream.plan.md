# LLP 0116: Pixel 10 Pro XL Stage0 Portability Workstream

**Type:** Plan
**Status:** Draft
**Systems:** Boot, Build, Device Support, Stage0
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-28
**Revised:** 2026-04-29
**Related:** LLP 0091, LLP 0105, LLP 0108, LLP 0111, LLP 0114, LLP 0124

## Summary

This plan defines a single, bounded parallel workstream the Linux build machine can run on the **Pixel 10 Pro XL** (`mustang`, Tensor G5) while the Nothing Phone (4a) Pro fleet remains the primary stage0 target.

The job is narrow: **port the Nothing source-kernel built-in-initramfs `expose-init` / `expose-tool` probe to the Pixel kernel and prove the same stage0 binary can run on Tensor.**

This is deliberately not the ordinary Pixel `boot.img` ramdisk path. LLP 0108 already showed that Pixel `boot.img` cmdline changes work, but that `boot.img` ramdisk swaps did not prove early-userspace control. This workstream tests the newer Nothing M7 mechanism from LLP 0114: a source-built kernel with `/expose-init` embedded through `CONFIG_INITRAMFS_SOURCE`, selected with `rdinit=/expose-init init=/expose-init`, and handed to the phone through non-persistent `fastboot boot`.

This is not a graphics, modem, camera, or daily-driver track. It is a portability and toolchain track. It uses the Pixel because:

- the Pixel's restore path is already proven (LLP 0108) - recovery is a fastboot/Android Flash Tool round-trip, not an EDL rescue exercise
- the Pixel kernel sources are public and Bazel/Kleaf-built
- it forces stage0 code and boot-image packaging to expose their device-abstraction boundary now, while there is still only one device they target

The Pixel does not get promoted to a primary device on the strength of this work. If portability fails, that is also a useful answer.

## Motivation

The current `src/phase0/nothing-builtin-init/` tree is implicitly Qualcomm/Nothing-shaped:

- `scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh` is one ~550-line script that knows about `FroggerPro` partition layout, vendor modules from the Nothing ramdisk, Qualcomm clang prebuilts, direct `make` kernel builds, and Nothing's stock `boot.img` repack rules.
- `expose-init.c` (~1550 lines) has few hard-coded Nothing facts, but its `STAGE0_*` knobs were exercised only against `FroggerPro` reality: Qualcomm storage modules, `/dev/block/by-name` shape, slot suffix discovery, metadata mounting, and source-kernel handoff timing.
- The boundary between *what stage0 does on every Expose phone* and *what stage0 does because the device is Nothing* is currently invisible.

A second device target is the cheapest test of that boundary. If `expose-init` runs unmodified on Tensor with a different kernel build system, partition layout, and vendor module set, that tells us the stage0 design is portable. If it does not, the failure is exactly the design feedback we want before the Nothing path ossifies.

This is also the right time to do this. The Nothing track just proved the source-kernel built-in-initramfs lane through M7, including native PID 1 execution, short dwell-then-handoff evidence, explicit `/dev`, storage bring-up, read-only metadata mounting, and a bounded control-plane window. The Pixel is restored to stock and confirmed bootable from `fastboot boot`; the build machine can explore the Tensor build path without consuming phone time.

## Scope

### In scope

- A Pixel-targeted source-kernel built-in-initramfs builder that preserves the Nothing builder's artifact contract while using the Pixel/Tensor kernel build system.
- A Tensor kernel source checkout and reproducible local build, producing the kernel artifact that the Pixel `boot.img` accepts.
- A footer-aware Pixel `boot.img` packaging path that preserves the LLP 0108 AVB/header metadata requirements while replacing the kernel with the Tensor source-built output.
- Transient `fastboot boot` probes on Pixel that first prove evidence-preserving native handoff, then optionally test the same lifecycle modes Nothing already exercised.
- An evidence bundle equivalent in spirit to the Nothing M7 evidence, captured with Pixel-specific marker handling.
- A later refactor pass on `src/phase0/nothing-builtin-init/` after hardware proves the Pixel path is real, extracting only the device boundary that has actually been observed.

### Out of scope

- Persistent flashing of any Pixel partition.
- First-probe no-handoff dwell without a proven durable evidence channel.
- GPU bring-up of any kind. LLP 0124 owns that question.
- Modem, camera, sensors.
- Pixel vendor-module loading or storage/control-plane work until the basic source-kernel built-in-initramfs handoff is proven.
- Any change to the Nothing critical path. If this workstream ever needs Nothing engineering attention, it yields immediately per LLP 0105's guardrails.

## Build-Machine Workstream

This is the part the build machine can chew on independent of phone state. Each milestone produces an artifact that is reviewable without a Pixel attached.

### Progress note: 2026-04-28

The first M1 source-discovery and build pass is recorded in `docs/pixel-10-pro-xl-stage0-portability-m1-notes.md`. It confirmed the Pixel 10 Pro XL codename `mustang`, range-fetched the active CP1A stock `boot.img` from Google's factory-image zip without downloading the whole archive, and matched the CP1A stock kernel release to Android common-kernel tag `android15-6.6-2025-10_r22` / commit `6eb5b2a8c46b6393ccde67a51f2e2f56277791c6`.

The build machine then reproduced the common/GKI side from `common-android15-6.6-2025-10` plus the `android15-6.6-2025-10_r22` pin. A plain Kleaf build succeeded as a toolchain smoke test, and a stamped build with `BUILD_NUMBER=14739656` produced `Image`, `Image.lz4`, `boot.img`, and `vmlinux` artifacts whose kernel release string matches the stock CP1A kernel exactly: `6.6.102-android15-8-g6eb5b2a8c46b-ab14739656-4k`.

M1 therefore stays open only for the Pixel/Tensor device-source question. Do not substitute Pixel 9 / Pixel 9a GS branches, Android Common branches, or the identified common-kernel tag as if any of them were proven Pixel 10 Pro XL device source. The repo now has `scripts/fetch-android-factory-boot-image.mjs`, `scripts/inspect-android-boot-kernel.sh`, and `scripts/setup-pixel-10-pro-xl-common-kernel-source.sh` for repeatable stock-kernel provenance, common-source checkout setup, and stamped common/GKI builds. The next cloud-builder decision is whether M2 waits for a real `mustang` / Tensor G5 device manifest or deliberately proceeds as a labeled common/GKI comparison artifact.

### Progress note: M2 common/GKI comparison artifact, 2026-04-28

The first M2 artifact is recorded in `docs/pixel-10-pro-xl-stage0-portability-m2-notes.md`. The repo now has `scripts/build-pixel-10-pro-xl-builtin-initramfs-boot-probe.sh`, which compiles the existing native `/expose-init`, injects a generated Kleaf defconfig fragment for `CONFIG_INITRAMFS_SOURCE`, builds the CP1A-matching public common/GKI kernel with `BUILD_NUMBER=14739656`, and repacks the CP1A stock `boot.img` with the generated `Image.lz4` while preserving the stock boot AVB footer metadata.

The build-machine artifact lives at `$HOME/expose-build/firmware/pixel-10-pro-xl/probe-images/pixel10xl-common-gki-builtin-initramfs-001/boot.img` and has SHA256 `38ee142ef6b41f0451727d3748b4a517a65bec25333f12d577d3270f1a536218`. Inspection confirms the stock-matching kernel release `6.6.102-android15-8-g6eb5b2a8c46b-ab14739656-4k` and embedded `CONFIG_INITRAMFS_SOURCE="/home/ccheever/expose-build/initramfs/pixel-10-pro-xl-pixel10xl-common-gki-builtin-initramfs-001/root"`.

As of 2026-05-04 the builder also supports `KLEAF_EXTRA_DEFCONFIG_FRAGMENT`
and `KLEAF_EXTRA_GIT_PROJECTS`, so Pixel comparison artifacts can combine the
generated built-in-initramfs fragment with a reviewed experiment-specific
fragment while keeping stamped symlinked-project provenance. The P-GREEN
MAX77759 package in
`docs/d6-fleet/runs/20260504T003755Z-p-green-max77759-boot-image-packaging.md`
uses that path.

This is deliberately labeled a common/GKI comparison artifact, not a proven Pixel 10 Pro XL / Tensor G5 production-device kernel. The next phone-side decision is whether to run it as a transient `fastboot boot` probe to answer the narrow question "does built-in `/expose-init` run and hand off on mustang under this common/GKI kernel?", while continuing to treat missing Tensor device source as the main source-coverage gap.

### Progress note: P1 common/GKI boot runs, 2026-04-28

The first two transient phone-side runs are recorded in `docs/pixel-10-pro-xl-stage0-portability-m2-notes.md`. Both runs were executed against Pixel 10 Pro XL serial `58160DLCQ001ZL` from `build-machine` with serial pinning.

`pixel10xl-common-gki-builtin-initramfs-001/boot.img` was accepted by `fastboot boot`, returned to Android, reached `sys.boot_completed=1`, and showed the replacement source-built common/GKI kernel in `/proc/version`. `/proc/cmdline` included `rdinit=/expose-init init=/expose-init expose.probe=pixel10xl-common-gki-builtin-initramfs-001 panic=30`. Same-boot logcat did not contain `EXPOSE-BUILTIN-NATIVE-INIT`.

A second artifact, `pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002`, enabled `NATIVE_INIT_STAGE0_POLL_HANDOFF=1`, `NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1`, `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`, and `STAGE0_DWELL_SECONDS=3`. It was also accepted by `fastboot boot`, returned to Android, reached `sys.boot_completed=1`, and showed the replacement source-built common/GKI kernel. Its post-boot bundle still had empty `logcat-builtin-initramfs.txt` and `logcat-last-builtin-initramfs.txt`; `logcat -L` was not available as a useful unprivileged evidence channel on this Pixel run.

This is good kernel-portability progress but not P1 success. The current common/GKI `boot.img` path proves that Pixel can transiently run our source-built kernel and return cleanly to stock Android. It does not yet prove native stage0 entry. The next technical frontier is Pixel first-stage ramdisk / bootconfig selection: stock `vendor_boot` / `init_boot` contributes `init=/init`, and relying only on `boot.img` cmdline append plus `CONFIG_INITRAMFS_SOURCE` has not produced observable `/expose-init` execution.

### Progress note: combined common/GKI + init_boot wrapper run, 2026-04-29

The next run is recorded in `docs/pixel-10-pro-xl-stage0-portability-m2-notes.md`. The repo now has `scripts/run-pixel-10-pro-xl-common-gki-init-boot-wrapper-probe.sh`, which builds a known-safe Pixel `init_boot` native-linger wrapper, flashes it to the active `init_boot` slot, boots the source-built common/GKI `boot.img` with transient `fastboot boot`, captures early and post-boot evidence, and restores the stock `init_boot` image.

The run at `/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T000947Z.summary.txt` flashed wrapper image SHA256 `fa0d7f68cf776bfddad0d1e264d9344360de8ea7ebd542ec924f4d1497324617` to `init_boot_b`, then `fastboot boot`ed source image SHA256 `38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3`.

This run reached Android with `sys.boot_completed=1`, `/proc/cmdline` contained `expose.probe=pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002`, `ro.bootimage.build.id` contained the wrapper marker `CP1A.260405.116`, and `expose-native-linger` was alive as a root process with parent PID `1` in both early and late evidence bundles. The stock `init_boot_b` image was restored afterward; the live control property returned to `CP1A.260405.005` and `/proc/cmdline` no longer contained the `expose.probe` append.

This is not the original built-in-initramfs P1 success condition, because `/expose-init` from `CONFIG_INITRAMFS_SOURCE` still has no evidence of execution. It is better progress than the prior inconclusive P1 attempts: Pixel first-stage entry is proven through `init_boot` while the source-built common/GKI kernel is active. The next milestone should replace the bounded native linger helper with the real stage0 native binary/control-plane shape and define whether this remains a Pixel-specific `init_boot` lane or becomes the general Pixel stage0 entry strategy.

### Progress note: expose-init PID 1 init_boot handoff under common/GKI, 2026-04-29

The next run replaced the bounded native-linger helper with the real shared `src/phase0/nothing-builtin-init/expose-init.c` binary in the Pixel `init_boot` wrapper lane. The builder now supports `WRAPPER_MODE=expose-init-poll-handoff-with-build-prop`: it moves stock `/init` to `/init.expose-stock`, installs the compiled `expose-init` as `/init`, configures `EXPOSE_STOCK_INIT_PATH=/init.expose-stock`, and keeps argv0 as `/init` for stock handoff compatibility.

The run at `/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T001859Z.summary.txt` flashed probe `init_boot` SHA256 `5faf74c7559973c3a0572f480b67821e0eecc2398c82aa64d222135d5846a247` to `init_boot_b`, then transiently booted the source-built common/GKI `boot.img` SHA256 `38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3`.

This run reached Android with `sys.boot_completed=1`. During the run, `/proc/cmdline` contained `expose.probe=pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002`, proving the transient source-built common/GKI boot image was active, and `ro.bootimage.build.id` was `CP1A.260405.117`, proving the probe `init_boot` ramdisk was active. The post-restore live check returned `ro.bootimage.build.id=CP1A.260405.005`, and live `/proc/cmdline` no longer contained the `expose.probe` append.

No persistent `expose-init` process was expected after this run, because the binary execs stock init after the bounded poll-handoff window. Logcat and `logcat -L` still did not retain useful stage0 markers on Pixel. The proof is therefore structural and behavioral: the only `/init` in the probe `init_boot` ramdisk was `expose-init`, stock init was renamed to `/init.expose-stock`, Android reached userspace, and the wrapper restored stock `init_boot` afterward.

This retires the next milestone from the prior note: Pixel has now run the real stage0 native binary as PID 1 through `init_boot` while the source-built common/GKI kernel was active. It still does not prove the original built-in-initramfs entrypoint, and it is still not "our own OS." The next useful frontier is to decide whether the Pixel workstream should spend another round on durable stage0 evidence, or proceed to a tightly bounded Pixel storage/control-plane probe in this proven `init_boot` lane.

### Progress note: Pixel storage/control flag smoke test, 2026-04-29

The next run enabled the first Tensor storage/control-plane flags in the proven Pixel `init_boot` lane: `EXPOSE_INIT_ENABLE_INSPECT_BY_NAME=1`, `EXPOSE_INIT_ENABLE_STORAGE_PROBE=1`, `EXPOSE_INIT_ENABLE_CONTROL_PLANE=1`, and `EXPOSE_INIT_STAGE0_CONTROL_SECONDS=4`, with the same 3-second poll-handoff window and stock handoff target `/init.expose-stock`.

The run at `/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T002946Z.summary.txt` flashed probe `init_boot` SHA256 `b11167bac466eccafe3097dad0d95d512fd9bf44ce42c3c8264ebb2c0e372c03` to `init_boot_b`, transiently booted the source-built common/GKI `boot.img` SHA256 `38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3`, and returned Android to `sys.boot_completed=1`.

During the run, both evidence bundles had `ro.bootimage.build.id=CP1A.260405.118` and `/proc/cmdline` contained `expose.probe=pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002`. After restore, the live device reported `ro.bootimage.build.id=CP1A.260405.005`, `sys.boot_completed=1`, stock fingerprint `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`, and no `expose.probe` in live `/proc/cmdline`.

This is an operational smoke-test success, not a storage/control proof. Enabling the Pixel storage/control flags did not break clean handoff or stock restore, but logcat, previous-logcat, and target-process evidence still did not retain the stage0 events needed to say whether `/dev/block/by-name`, read-only partition probes, metadata mounting, or the control loop actually ran. The next engineering step should be a durable Pixel stage0 evidence channel; otherwise deeper Pixel storage/control runs will remain structurally plausible but diagnostically opaque.

### Progress note: Pixel runtime buildprop evidence channel, 2026-04-29

The next step added and proved a durable evidence channel for the Pixel `init_boot`
`expose-init` lane. When `EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER=1`, `expose-init`
rewrites the ramdisk `/system/etc/ramdisk/build.prop` key
`ro.bootimage.build.uuid` before handing off to stock init, then appends detailed
`ro.bootimage.expose.*` runtime properties. This uses the only Pixel `init_boot`
surface LLP 0108 had already shown to survive into normal Android: stock init's
internal loading of ramdisk build properties.

Two runs validated the channel:

- `/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T010913Z.summary.txt`
  used the 3-second poll window, flashed probe `init_boot` SHA256
  `3332e418bda1da69ba0fab40ea9feb62755fddd27878106f0da7059eca6184bb`,
  reached Android, and exposed
  `ro.bootimage.build.uuid=expose-v1-by0-st0-ct0-md-1` plus detailed
  `ro.bootimage.expose.*` values in both early and late evidence bundles.
- `/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T011216Z.summary.txt`
  repeated the same probe with `EXPOSE_INIT_STAGE0_SECONDS=10`, flashed probe
  `init_boot` SHA256
  `429033c0cd6ebfe0a2e716ef4c2896e342bbeaa71cb0754bac1447de11a21391`,
  and preserved the same runtime conclusion with `ro.bootimage.expose.poll=10`.

Both runs restored stock `init_boot_b`: after restore,
`ro.bootimage.build.id=CP1A.260405.005`, `ro.bootimage.build.uuid` returned to
the stock UUID, and `ro.bootimage.expose.stage0` was absent.

This converts the previous storage/control smoke test from opaque to diagnosed.
Pixel stage0 did run as PID 1 and did publish post-handoff runtime facts, but
`/dev/block/by-name` was still absent after both 3 and 10 seconds
(`sysblk=32`, `devblk=33`, `byname=0`). Therefore the storage probe and control
plane did not run (`storage=0`, `control=0`, `metadata=-1`). The next frontier
is not a deeper control-plane probe; it is a Tensor early-storage/by-name
strategy, likely involving Pixel uevent handling, by-name synthesis, or vendor
ramdisk module/ueventd behavior.

### Progress note: Pixel sysfs partition diagnostic, 2026-04-29

The next step extended the same runtime buildprop marker with the explicit
`/dev` synthesis scan details. The run at
`/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T012851Z.summary.txt`
used the 10-second Pixel `init_boot` `expose-init` lane and flashed probe
`init_boot` SHA256
`cd91f50df120129233b9e1da9772e800c5fd0a854c134b291fa7c9ee79edb227`.

The probe returned to Android under the source-built common/GKI boot image,
preserved the probe `init_boot` marker `ro.bootimage.build.id=CP1A.260405.124`,
and restored stock `init_boot_b` afterward. The durable marker was:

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

This narrows the Tensor storage frontier again. Stage0 can enumerate sysfs block
devices and synthesize `/dev/block/*` nodes without failures, but the visible
sysfs block set does not expose partitions, `DEVTYPE=partition` uevents, or
`PARTNAME=` fields before handoff. Therefore the missing by-name tree is not
just a ueventd/symlink gap. The next Pixel storage experiment should inspect the
actual stage0 block-device names and parent devices, then decide whether to
trigger partition rescans or bring in the Pixel first-stage/vendor-ramdisk
storage initialization path.

### Progress note: Pixel block-parent diagnostic, 2026-04-29

The next step extended the runtime marker again to record whether the stage0
`/sys/class/block` entries are virtual or backed by real device parents. The run
at
`/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T013955Z.summary.txt`
used the same 10-second Pixel `init_boot` `expose-init` lane and flashed probe
`init_boot` SHA256
`c91e97176aa121629e6139ba083cd986ca96b80361a049f1a0732638db0b9072`.

The probe returned to Android under the source-built common/GKI boot image,
preserved the probe `init_boot` marker `ro.bootimage.build.id=CP1A.260405.125`,
captured early evidence at
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T014131Z`
and late evidence at
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T014141Z`,
then restored stock `init_boot_b` afterward. The durable marker was:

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

After restore, the device reported `sys.boot_completed=1`,
`ro.bootimage.build.id=CP1A.260405.005`, stock `ro.bootimage.build.uuid`, and no
`ro.bootimage.expose.stage0`.

This closes the partition-rescan branch for now: the 32 block devices visible to
Pixel stage0 are all virtual `loop*`/`ram*` style devices, and there are zero
real block parents before stock first-stage init runs. The next Pixel storage
step should be a build-machine inventory of the Pixel `vendor_boot` ramdisk
module and first-stage init storage setup, followed by the smallest hardware
probe that loads or triggers the missing real-storage path before rechecking
`/sys/class/block`.

### Progress note: Pixel UFS module-loading diagnostic, 2026-04-29

The next step inventoried the Pixel stock ramdisk storage setup and ran the
smallest UFS module-loading probe in the proven `init_boot` `expose-init` lane.
Stock `vendor_boot.img` carries bootconfig values
`androidboot.boot_devices=3c400000.ufs` and
`androidboot.load_modules_parallel=true`, and `fstab.laguna` points first-stage
storage paths at `/dev/block/platform/3c400000.ufs/by-name/...`. The kernel
modules themselves are in stock `vendor_kernel_boot.img`: `ufs.ko` appears in
`lib/modules/modules.load` and advertises the `google,ufshc` device-tree alias.
The minimal dependency closure from `modules.dep` was:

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

The repo now has `scripts/pixel-10-pro-xl-stage0-ufs.modules.load` plus Pixel
builder/runner support for `EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES=1`. The
module-load result is also published in the Pixel runtime buildprop marker so
post-handoff Android can report whether stage0 actually requested, loaded, or
failed the list.

The hardware run at
`/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T015718Z.summary.txt`
flashed probe `init_boot` SHA256
`1519b8989a68e2f9513e82b0822c234e1182254400dab11394ad80b6e41d7b95`, captured
early evidence at
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T015854Z`
and late evidence at
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T015904Z`,
then restored stock `init_boot_b`. After restore, Android reported
`sys.boot_completed=1`, `ro.bootimage.build.id=CP1A.260405.005`, stock
`ro.bootimage.build.uuid`, and no `ro.bootimage.expose.stage0`.

The durable marker was:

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
```

This is useful negative progress. Stage0 can load the minimal Pixel UFS
dependency chain without module failures, but that alone still does not produce
any real block parent before stock first-stage init. The missing storage path is
therefore not simply "load `ufs.ko` and its dependencies from PID 1." The next
Pixel storage diagnostic should inspect the UFS platform-device and driver-bind
state directly: whether `/sys/bus/platform/devices/3c400000.ufs` exists, whether
the UFS driver is registered and bound, and whether kmsg reports probe deferral
or missing resources.

### Progress note: Pixel UFS platform-device diagnostic, 2026-04-29

The S0.P platform-device/driver-bind diagnostic ran on `build-machine` against
Pixel serial `58160DLCQ001ZL` using the proven common/GKI `boot.img` plus
`init_boot` wrapper lane. The detailed decision record is
`docs/pixel-s0p-platform-device-diagnostic.md`.

The result is no longer "no signal." The diagnostic confirms that
`/sys/bus/platform/devices/3c400000.ufs` exists before stock first-stage init,
and that a UFS platform driver is registered, but the device is not bound during
the stage0 window:

```text
ro.bootimage.expose.ufsdiag=1
ro.bootimage.expose.ufsdev=1
ro.bootimage.expose.ufsreg=1
ro.bootimage.expose.ufsbound=0
ro.bootimage.expose.ufsdriver=-
ro.bootimage.expose.ufsdefdev=1
ro.bootimage.expose.ufsdefufs=1
ro.bootimage.expose.ufsdefsample=3c400000.ufs_platform:_wait_for_supplier__da9188mfd_da9188-regulator_regulators_da9189_buck_13s
```

This surfaces a concrete next trigger: `3c400000.ufs` is deferred waiting for
the `da9189_buck_13s` regulator supplier under `da9188mfd` /
`da9188-regulator`. The Pixel lane should remain bounded to that supplier path.
Do not start Pixel writable-rootfs work until a follow-up regulator-supplier
probe makes a real block parent appear before stock init.

### Progress note: Pixel UFS module closure and read-only storage/control, 2026-04-29

The bounded S0.P follow-up cleared the Tensor UFS supplier chain. The detailed
record is in `docs/pixel-s0p-platform-device-diagnostic.md`.

The first follow-up added `da9188-regulator.ko`, which cleared the original
`da9189_buck_13s` regulator blocker and exposed a new named UFS deferral on
`cpm_rst_hsios_resets`. The second added `rst-cpm.ko`, which cleared that reset
supplier and exposed `cpm_clk_hsios_aux_clk`. The third added `clk-cpm.ko`, and
`3c400000.ufs` then bound to `google-ufshcd` before stock first-stage init:

```text
summary=/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T045836Z.summary.txt
module_source=scripts/pixel-10-pro-xl-stage0-ufs-da9188-regulator-rst-clk-cpm.modules.load
ro.bootimage.expose.ufsbound=1
ro.bootimage.expose.ufsdriver=google-ufshcd
ro.bootimage.expose.realblk=93
ro.bootimage.expose.byname=88
ro.bootimage.expose.partname=88
```

The proven minimal module closure is:

```text
trusty-core.ko
trusty-ipc.ko
goog-mba-cpm-iface.ko
rst-cpm.ko
clk-cpm.ko
gsa.ko
gs_domain_idle.ko
systrace.ko
sbb-mux.ko
da9188-core.ko
da9188-regulator.ko
google_ip_idle_notifier.ko
ufs.ko
```

A follow-up storage-only run enabled by-name inspection and read-only storage
probe with the same module closure:

```text
summary=/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T050437Z.summary.txt
ro.bootimage.expose.storage=1
ro.bootimage.expose.storageboot=1
ro.bootimage.expose.storageinitboot=1
ro.bootimage.expose.storagevendorboot=2
ro.bootimage.expose.storagesuper=1634485351
ro.bootimage.expose.storagemetadata=1
```

`storagesuper=1634485351` is `0x616c4467`, the logical-partition geometry magic
at the probed `super` offset. `storagemetadata=1` means metadata mounted
read-only and was unmounted before handoff.

A final no-payload control-plane run kept storage read-only and verified the
bounded control loop can run with metadata mounted:

```text
summary=/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T050729Z.summary.txt
ro.bootimage.expose.storage=1
ro.bootimage.expose.control=1
ro.bootimage.expose.metadata=1
ro.bootimage.expose.ufsbound=1
ro.bootimage.expose.ufsdriver=google-ufshcd
```

All runs restored stock `init_boot_b`; the post-restore state returned to
`sys.boot_completed=1` and `ro.bootimage.build.id=CP1A.260405.005`.

This clears P3's early Tensor storage question for the proven Pixel `init_boot`
wrapper lane: Pixel stage0 can see real UFS storage, stable by-name partition
identities, read boot-chain headers, mount metadata read-only, and run a bounded
no-payload control loop. It does not approve Pixel writable-rootfs work; any
persistent storage target still needs a separate recovery-mapped decision.

### Progress note: Pixel D1a display/input inventory, 2026-04-29

LLP 0120 now has a Pixel D1a display/input decision record at
`docs/pixel-display-path-decision.md`. This is stock-artifact and stock-Android
evidence, not a Pixel no-handoff display proof.

The decision classifies Pixel as **LLP 0120 Path B for display-driver
locality**. Stock Android exposes DRM/KMS and `/dev/dri`, not a framebuffer or
VT console: `/sys/class/drm` and `/dev/dri/card0`/`card1`/`card2`/`renderD128`
exist, while `/sys/class/graphics`, `/dev/fb0`, `/dev/tty0`, and `/dev/tty1`
are absent. SurfaceFlinger identifies `vs-drm` on `card0`, `drm_g2d` on
`card1`, and a PowerVR D-Series DXT-48-1536 GLES stack.

The module inventory splits across boot-chain images:

- `vendor_kernel_boot` carries `drm_display_helper.ko`, `gs-drm-connector.ko`,
  `gs-panel.ko`, `mipi-dsi2h.ko`, `mipi-cdphy.ko`, `vs_drm.ko`, Google touch
  helpers, and the panel-family modules.
- `vendor_dlkm.img` carries `panel-gs-s6e3hc4.ko`, `drm_g2d.ko`,
  `pvrsrvkm.ko`, `syna_touch.ko`, and the CS40L26 haptics modules.

The first conservative display module list is now
`scripts/pixel-10-pro-xl-stage0-display-drm-core.modules.load`. It combines the
proven S0.P UFS closure with the vendor-kernel-boot DRM/display controller and
active BMEA panel modules. It deliberately excludes `vendor_dlkm` modules until
the Pixel wrapper can mount or stage `vendor_dlkm` read-only.

A handoff-only package validation artifact was built from that list:

```text
/home/ccheever/expose-build/images/pixel-d1a-display-drm-core-handoff-001/init_boot.img
sha256=76f78ab7bda282cc2db5d8de0a8777183590cc24426762e605e6051338eb7c3b
```

This is not a D1b proof. It only validates the Pixel init_boot packaging path
with the display module list wired in. A pre-keyboard-status build against the
current Pixel poll-handoff wrapper correctly fails because that status mode
requires `POLL_NO_HANDOFF`, USB control, and USB control bind. The next Pixel
display implementation task is therefore a no-handoff/pre-keyboard wrapper mode,
not a broader module-list expansion.

The active display identity is `google-mtea` / `BMEA-A0D-00`, and the
`google,gs-mtea` alias maps to `panel-gs-bmea.ko`. The touchscreen is
`synaptics_tcm_touch` at `/sys/devices/platform/db33000.spi/spi_master/spi20/spi20.0`
through `syna_touch.ko` plus Google touch helper modules.

This also resolves the LLP 0120/0124 naming clash for D1a.P. The display-driver
verdict is LLP 0120 Path B; LLP 0124's proprietary PowerVR Path B remains a
separate graphics-stack research option and is not approved by this inventory.
The next bounded Pixel display step is a serial-pinned D1b pre-keyboard/no-handoff
inventory probe in the proven `init_boot` wrapper lane, after the S0.P module
closure, and still without any writable-rootfs behavior.

### Progress note: Pixel D1b no-handoff/pre-keyboard build artifact, 2026-04-29

The Pixel `init_boot` builder now supports
`WRAPPER_MODE=expose-init-poll-no-handoff-with-build-prop`, using the same
shared `expose-init` no-handoff/payload/USB-control guards that the Nothing D1b
lane uses. The Pixel mode requires durable evidence and a payload, and
pre-keyboard status requires USB control plus USB gadget bind. This closes the
build-time wrapper gap identified by D1a without booting the phone.

The prepared D1b artifact is:

```text
/home/ccheever/expose-build/images/pixel-d1b-display-drm-core-prekbd-nohandoff-001/init_boot.img
sha256=047c2de0722c3d98f08a8fcfe931773d73bc5bb3ce37c0d57daeb954605bc552
build_log=/home/ccheever/expose-build/images/pixel-d1b-display-drm-core-prekbd-nohandoff-001/build.log
```

Build inputs and behavior:

- mode: `poll_no_handoff`, 45-second poll window, `EXPOSE_INIT_ENABLE_EXIT_BOOTLOADER=1`
- evidence/control: pmsg evidence, explicit `/dev`, HID gadget control, pre-keyboard status
- storage: by-name inspection, read-only storage probe, bounded control plane, no writable-rootfs behavior
- modules: `scripts/pixel-10-pro-xl-stage0-display-drm-core.modules.load`
- payload rc: `scripts/pixel-10-pro-xl-stage0-d1b-prekeyboard.rc`

Ramdisk verification confirmed `init`, `init.expose-stock`, `expose-tool`,
`expose-rc`, and `expose-modules.load` are present; `init` and `expose-tool`
are static AArch64 ELFs. The payload rc is intentionally inventory-only: it
lists by-name, DRM, DRI, graphics, `/dev`, `/proc/fb`, and reads the `super`
logical-partition geometry prefix. It does not run the DRM smoke renderer.

The first serial-pinned phone run used that artifact on Pixel serial
`58160DLCQ001ZL`. The runner summary is
`/home/ccheever/expose-build/images/pixel-d1b-prekeyboard-20260429T060721Z.summary.txt`;
post-restore evidence is
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T061414Z`.
The run flashed `init_boot_b`, used `fastboot boot` for the source-built
common/GKI boot image (`sha256=38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3`),
and timed out waiting 180 seconds for no-handoff fastboot recovery. A later host
poll saw the Pixel back in fastboot as `Mass Storage`; stock `init_boot_b` was
restored manually and Android returned to `sys.boot_completed=1` on stock build
`CP1A.260405.005`.

That is useful recovery evidence, but it is not D1b display evidence. The
post-restore capture did not retain `EXPOSE-STAGE0`/pre-keyboard status, pmsg,
pstore, dmesg, or previous-boot logcat data, and the Linux build host cannot
currently read the likely HID/input endpoints unprivileged. The runner has been
updated to wait 420 seconds for fastboot return and to write a host USB poll log
covering adb, fastboot, USB device lines, ttyACM, hidraw, and input-node
permissions during the no-handoff wait.

The evidence-channel step has now been attempted rather than merely staged:
`scripts/setup-expose-stage0-linux-usb-permissions.sh` installed Linux udev
rules for Expose CDC ACM (`1d6b:0104`) and vendor HID (`1d6b:0106`) endpoints,
and the build-machine audit reports `rules_present=1`. The Pixel D1b runner
supports `ENABLE_LINUX_ACM_MONITOR=1` to launch
`scripts/monitor-linux-usb-serial-console.sh` during the no-handoff wait and to
record the monitor output.

A Linux-ACM D1b artifact is prepared for the next run:

```text
/home/ccheever/expose-build/images/pixel-d1b-display-drm-core-prekbd-acm-nohandoff-001/init_boot.img
sha256=34f398d65e89b38ca2a21399e9dbeca5d273da6983a6d36d190e0e5e29544e32
build_log=/home/ccheever/expose-build/images/pixel-d1b-display-drm-core-prekbd-acm-nohandoff-001/build.log
```

It keeps the same bounded display inventory payload and module list, but binds
CDC ACM instead of vendor HID so Linux can use the serial monitor once udev
permissions are installed. That phone run completed as
`/home/ccheever/expose-build/images/pixel-d1b-prekeyboard-20260429T065306Z.summary.txt`:
Pixel returned to fastboot as `mustang` on slot `b` after 266 seconds, stock
`init_boot_b` was restored, and Android returned to `sys.boot_completed=1`, but
the ACM monitor ended `result=no_device` and post-restore Android retained no
pre-keyboard markers.

A follow-up role-force ACM image was built on Hetzner Builder 1
(`expose-builder-pixel-a`) and copied to the phone host:

```text
/home/ccheever/expose-build/images/pixel-d1b-display-usb-drm-core-prekbd-acm-roleforce-nohandoff-001/init_boot.img
sha256=ee49052aedc8225acf5b48a67f7a06685d9643ef321c1057de2a11f26e6e7920
build_log=/home/ccheever/expose-build/images/pixel-d1b-display-usb-drm-core-prekbd-acm-roleforce-nohandoff-001/build.log
```

That image adds
`scripts/pixel-10-pro-xl-stage0-display-usb-drm-core.modules.load`, which
extends the proven UFS/display list with Pixel USB role, TCPC/eUSB2, and
`dwc3-google` modules from `vendor_kernel_boot`, and enables Pixel-aware USB
role/driver diagnostics for `c450000.usb3`, `c400000.dwc3`,
`c410000.usb_phy`, and `goog_usb_role_sw`. The phone run completed as
`/home/ccheever/expose-build/images/pixel-d1b-prekeyboard-20260429T072319Z.summary.txt`:
Pixel returned to fastboot after 335 seconds, stock `init_boot_b` was restored,
and Android returned to `sys.boot_completed=1`, but ACM again ended
`result=no_device` and no pre-keyboard display markers survived.

Interpretation after the no-handoff ACM attempts: S0.P and D1a.P remained
useful, and the no-handoff recovery path was repeatable, but the planned Pixel
USB evidence-channel fix was consumed. That made a retained non-USB evidence
route the next useful aggressive Pixel step.

### Progress note: Pixel D1b handoff-marker pre-keyboard display evidence, 2026-04-29

The next Pixel run used the proven handoff build-property marker channel instead
of another no-handoff USB endpoint. This is less pure than D6 no-handoff, but it
buys retained pre-stock-init display facts while keeping recovery automatic.

Builder 1 (`expose-builder-pixel-a`) produced:

```text
/home/ccheever/expose-build/images/pixel-d1b-display-usb-drm-core-prekbd-handoff-props-001/init_boot.img
sha256=f007f12692699e757306ed13af58ff910a29c30efedba8c0517e3422b3eb7e1e
build_log=/home/ccheever/expose-build/images/pixel-d1b-display-usb-drm-core-prekbd-handoff-props-001/build.log

/home/ccheever/expose-build/images/pixel-d1b-display-usb-drm-core-prekbd-handoff-props-final-001/init_boot.img
sha256=11d2f4dc5c6801136de48edd649720f2383c34e6dc5b28de1388026728fe94d5
build_log=/home/ccheever/expose-build/images/pixel-d1b-display-usb-drm-core-prekbd-handoff-props-final-001/build.log
```

The final artifact changes the retained pre-keyboard status from tick 0 to the
last pre-handoff sample. The phone run is:

```text
summary=/home/ccheever/expose-build/images/pixel-d1b-display-usb-drm-core-prekbd-handoff-props-final-001/run-20260429T-prekbd-handoff-final.summary.txt
early_evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T085103Z
late_evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T085123Z
```

It flashed `init_boot_b`, temporarily booted the common/GKI probe image,
captured Android-visible `ro.bootimage.expose.*` markers, restored stock
`init_boot_b`, and returned to stock Android with
`sys.boot_completed=1`. The retained runtime facts were:

```text
ro.bootimage.expose.stage0=1
ro.bootimage.expose.mode=poll_handoff
ro.bootimage.expose.poll=20
ro.bootimage.expose.modreq=44
ro.bootimage.expose.modload=43
ro.bootimage.expose.modfail=0
ro.bootimage.expose.ufsdev=1
ro.bootimage.expose.ufsreg=1
ro.bootimage.expose.ufsbound=1
ro.bootimage.expose.ufsdriver=google-ufshcd
ro.bootimage.expose.byname=88
ro.bootimage.expose.realblk=93
ro.bootimage.expose.storage=1
ro.bootimage.expose.storagemetadata=1
ro.bootimage.expose.prekbd=1
ro.bootimage.expose.prekbdtick=20
ro.bootimage.expose.prekbddrm=1
ro.bootimage.expose.prekbddrmsample=version
ro.bootimage.expose.prekbdc0s=0
ro.bootimage.expose.prekbdc0d=0
ro.bootimage.expose.prekbddri=0
ro.bootimage.expose.prekbdfb0s=0
ro.bootimage.expose.prekbdfb0d=0
```

Interpretation: Pixel is now stronger as a parallel storage/rootfs hedge than it
was under the old "bounded hedge" posture. Early UFS/by-name/metadata are real
in the `init_boot` wrapper lane, and the phone survived two aggressive handoff
display-marker cycles with automatic stock restore. But the D6 display lane is
not promoted: after a 20-second pre-handoff window and the Pixel display/USB/DRM
module closure, the only DRM class entry is still `version`; there is no
`/sys/class/drm/card0`, `/dev/dri/card0`, fbdev, or VT console before stock
init. The current named Pixel display blocker is display bind/probe completion,
not generic evidence retention or storage.

### Progress note: Pixel display driver deferral diagnostic, 2026-04-29

The next Pixel run added a targeted display platform-device/driver-bind
diagnostic to the same handoff-marker lane. Builder 1 (`expose-builder-pixel-a`)
produced:

```text
/home/ccheever/expose-build/images/pixel-d1b-display-driver-diag-handoff-props-001/init_boot.img
sha256=55ef38580ae938f8cd6ad17437d0e065ecfe6e5bb66db70ef13963d8f7c3bcd2
build_log=/home/ccheever/expose-build/images/pixel-d1b-display-driver-diag-handoff-props-001/build.log
```

The phone run is:

```text
summary=/home/ccheever/expose-build/images/pixel-d1b-display-driver-diag-handoff-props-001/run-20260429T-display-driver-diag.summary.txt
early_evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T090749Z
late_evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T090810Z
```

It flashed `init_boot_b`, temporarily booted the common/GKI probe image,
captured Android-visible `ro.bootimage.expose.*` markers, restored stock
`init_boot_b`, and returned to stock Android with `sys.boot_completed=1`.
Storage stayed healthy (`ufsbound=1`, `ufsdriver=google-ufshcd`, `byname=88`,
`storage=1`, `storagemetadata=1`) while the display diagnostic narrowed the
missing-`card0` path:

```text
ro.bootimage.build.uuid=expose-v7-by88-ml43-mf0-ufsb1-dc0-dd0-dp1-ds1-pc0
ro.bootimage.expose.dispdiag=1
ro.bootimage.expose.dispdrv=1
ro.bootimage.expose.dispdrvsample=vs-drm
ro.bootimage.expose.dispsub=1
ro.bootimage.expose.dispsubb=1
ro.bootimage.expose.dispcard0=0
ro.bootimage.expose.dispcard0dev=0
ro.bootimage.expose.dispdefdp=1
ro.bootimage.expose.dispdefdsi=1
ro.bootimage.expose.dispdefec=1
ro.bootimage.expose.dispdefsample=dp-encoder__icc_gsw__ee00000.dc9x00_platform:_supplier_icc_gmc_not_ready_debug_kinfo__efd8000.d
```

This means `vs-drm` is registered and the display subsystem exists/binds before
handoff, but `dp-encoder` / `icc_gsw` is deferred waiting on `icc_gmc` for the
`ee00000.dc9x00` display path. A no-flash stock Android inventory after restore
showed the exact platform-device names for the next probe:
`icc_gmc`, `icc_gsw`, `ee00000.dc9x00`, `efd8000.dsi2host`,
`sswrp_dpu@ec00000:display-subsystem`,
`sswrp_dpu@ec00000:dp-encoder`,
`sswrp_dpu@ec00000:gs-dsi0-connector`, and
`sswrp_dpu@ec00000:gs-dsi1-connector`.

This is progress, but it does not promote Pixel to D6 display lead. The next
Pixel display step should be an ICC/display-supplier diagnostic that reports
existence, binding, and deferred-supplier samples for those exact nodes. If that
clears `icc_gmc` / `icc_gsw` and produces `/dev/dri/card0`, Pixel can be
reconsidered as a display co-lead; until then it remains an active parallel
hedge with strong storage and a named display blocker.

### Progress note: Pixel display supplier-bind closure, 2026-04-29

The aggressive supplier-bind follow-up cleared several concrete blockers in
the Pixel handoff-marker lane. Builder 1 produced and `build-machine` ran the
following images with automatic stock `init_boot_b` restore:

```text
pixel-d1b-display-icc-bind-handoff-props-001
sha256=5766f076e0566675053defa5a243c2238387f13d74f4bd84f56964a1b1f3fe9a

pixel-d1b-display-icc-irm-handoff-props-001
sha256=7396aa97fa5a9fb3e7f1e47c2c356164b48e339013efb5794bc72dfb9dae7458

pixel-d1b-display-dc9-suppliers-handoff-props-001
sha256=8eb7cc077ecdea9cc1f196df347e99a5e8acb7af2aae1b65dad937c7f0bea05a

pixel-d1b-display-dsi-i2c-handoff-props-001
sha256=dbb3ca879bdf06553838ee12b346881a00f331f2a24066d98bd989e1152cfd5c

pixel-d1b-display-mipi-panel-bind-handoff-props-001
sha256=59ca13e6df4f59a9a8102964f3dd033640a510a6f26dbc2d1d0df4967222bbca

pixel-d1b-display-dpu-block-bind-handoff-props-001
sha256=5d3351f782f1b07def9546196d9cd422ace7cbb689f09de122361db618f79680
```

The result is real forward movement but still no display node. `icc_gmc` and
`icc_gsw` now bind to `google-icc`, `ee00000.dc9x00` binds to `vs-dc`,
`efd8000.dsi2host` binds to `dw-mipi-dsi2h-vs`, both CDPHY nodes bind, and all
four DPU FE/BE/WB blocks bind. The latest retained marker set is:

```text
ro.bootimage.expose.dispcard0=0
ro.bootimage.expose.dispcard0dev=0
ro.bootimage.expose.dispiccgmcb=1
ro.bootimage.expose.dispiccgswb=1
ro.bootimage.expose.dispdc9b=1
ro.bootimage.expose.dispd2hb=1
ro.bootimage.expose.dispcdphyb=2
ro.bootimage.expose.dispdpub=4
ro.bootimage.expose.dispdpb=0
ro.bootimage.expose.dispexact=g=google-icc_s=google-icc_c=vs-dc_h=dw-mipi-dsi2h-vs_p=-_m=-_x=2_y=4
```

At this point in the sequence, Pixel's display blocker was no longer the ICC/DC
supplier chain; it had narrowed to the `vs_dp` /
`sswrp_dpu@ec00000:dp-encoder` bind path. The following progress note supersedes
that blocker by producing `card0` in the same handoff-marker lane.

### Progress note: Pixel card0 and KMS target commit, 2026-04-29

The next Pixel display-substrate follow-up cleared the prior `vs_dp`/panel
blocker in the handoff-marker lane. Adding the DA9188 GPIO and SLG/BMEA-related
closure produced `/sys/class/drm/card0`, `/dev/dri/card0`, bound `vs-drm`,
bound `dsi2host`, and the active `panel-gs-bmea` / `google_gs-mtea` panel
before stock init:

```text
summary=/home/ccheever/expose-build/images/pixel-d1b-display-da9188-gpio-bmea-slg-handoff-props-001/run-20260429T-display-da9188-gpio-bmea-slg.summary.txt
sha256=9a51407d81bebf1cea3807ed7be52752f3d538c527e96d92ccf589be232502a1
```

The follow-up payload inventory selected the primary Pixel KMS target:

```text
summary=/home/ccheever/expose-build/images/pixel-d1b-display-card0-inventory-control-handoff-props-002/run-20260429T-display-card0-inventory-control.summary.txt
sha256=a4e5ad41b6e8bc0eac5cedf4e399c0c76486ec827450ccb2aa9c4ab7c311d710
paydrminv=r=ok_st=planes_c=2_e=5_k=4_p=14_t=497:468:31:252:1344x2992:XR24
```

The targeted smoke payload then used connector `497`, CRTC `31`, primary plane
`252`, mode `1344x2992`, and format `XR24`; atomic `TEST_ONLY` plus child
nonblocking real commit returned success:

```text
summary=/home/ccheever/expose-build/images/pixel-d1b-display-card0-target-postmin-handoff-props-001/run-20260429T-display-card0-target-postmin.summary.txt
sha256=1002911f46be9fdc5ce492406ed7663fa8dba7f345b12211ce4afb38a2f32901
paydrmtgt=r=ok_st=atomic_child_m=target-atomic-child-nonblock_t=497:31:252:1344x2992:XR24:504:e0
```

This changed Pixel's status materially at this stage of the series: Pixel was
no longer blocked on early storage or on creating the primary display DRM node in
the proven `init_boot` wrapper lane. The caveat was that this success was still
in the handoff-marker lane until the later attended no-handoff visibility run.

### Progress note: Pixel no-handoff D3 visibility, 2026-04-29

The next two no-handoff Pixel attempts used the proven KMS tuple and
bootloader-exit recovery path:

```text
visible_summary=/home/ccheever/expose-build/images/pixel-d3-card0-visible-nohandoff-bootloader-001/run-20260429T-visible-nohandoff.summary.txt
visible_sha256=f94b946b61d32ddbc0bb7ca8b5f618996fa5355710f4e0e670e128ca44003f77
visible_recovery=/home/ccheever/expose-build/images/pixel-d3-card0-visible-nohandoff-bootloader-001/recovery-watch-20260429T1425Z.log

acm_summary=/home/ccheever/expose-build/images/pixel-d3-card0-acm-nohandoff-bootloader-001/run-20260429T-acm-nohandoff.summary.txt
acm_sha256=d48196a455de545daa773e4505a484d65b335353ada7f1c371cd57cedb351fd1
acm_monitor=/home/ccheever/expose-build/images/pixel-d3-card0-acm-nohandoff-bootloader-001/run-20260429T-acm-nohandoff.acm-monitor
```

Both runs were recoverable. Pixel eventually returned to fastboot as serial
`58160DLCQ001ZL`, product `mustang`; stock `init_boot_b` was restored; Android
returned to `sys.boot_completed=1` on stock build `CP1A.260405.005`. The ACM
variant used a 600-second wait window and proved that this wider window is the
right default for Pixel no-handoff bootloader-return probes.

`scripts/run-pixel-10-pro-xl-d1b-prekeyboard-probe.sh` now uses that 600-second
default and adds a second 600-second recovery watch after a primary timeout, so
future risky Pixel no-handoff runs can still restore stock if fastboot returns
late.

The negative result from those unattended runs was evidence/control: no
`/data/local/tmp` marker survived, no `/debug_ramdisk` marker survived after
restore, production Android did not expose useful pmsg/pstore/dmesg/previous-logcat
evidence, and the Linux ACM monitor ended `result=no_device`. That made
an attended panel observation or a new retained/live evidence channel the next
useful gate.

The attended visible-hold rerun then proved physical D3 output on the built-in
Pixel display:

```text
summary=/home/ccheever/expose-build/images/pixel-d3-card0-visible-nohandoff-bootloader-001/run-20260429T200158Z-attended-visible.summary.txt
postrestore_evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T201021Z
human_observed_display=1
human_observed_display_note=Expose D3 DRM and a bunch of colors
human_observed_display_cycle=1
human_observed_display_cycle_note=cycled to a different boot screen, then returned to rainbow EXPOSE D3 DRM screen
no_handoff_fastboot_return=1
fastboot_return_product=mustang
postrestore_boot_completed=1
```

The phone returned to fastboot after 458 seconds, restored stock `init_boot_b`,
and booted stock Android again. This promotes Pixel from display-substrate
candidate to D3-visible candidate. It still does not satisfy D6 because there is
no USB keyboard input, interactive shell, rootfs persistence, or live host
control channel in the no-handoff session.

### Progress note: Pixel D4 keyboard-observe payload and topology miss, 2026-04-29

Builder 1 produced `pixel-d4-card0-keyboard-observe-nohandoff-001`
(`sha256=011106793652ebfbdb64155a0b773d7e8c6b2daa135d55f5f4e646ab6f738706`).
The payload keeps the D3 DRM surface visible, writes candidate Pixel USB-C
role-switch paths to `host`, opens `/dev/input/event*`, and renders keyboard
event counts plus the last observed key event to the screen.

The attended run
`/home/ccheever/expose-build/images/pixel-d4-card0-keyboard-observe-nohandoff-001/run-20260429T202823Z-attended-d4-keyboard.summary.txt`
timed out without the normal automatic fastboot return. During cleanup the
Pixel serial was absent from `build-machine` `adb`/`fastboot`; the `18d1:4e11`
device still visible on the host was the Nothing phone, not Pixel. A manual
restore watcher later saw Pixel fastboot at `20260429T205012Z`, restored stock
`init_boot_b`, rebooted, and stock Android returned on slot `_b` with
`sys.boot_completed=1`.

This is a D4 setup/topology miss, not a D4 keyboard failure. The next Pixel D4
run should start with the physical path fixed: Pixel USB-C into a USB-C
OTG/powered hub, keyboard into the hub, optional PD power into the hub, and a
known manual path back to bootloader/`build-machine` for stock restore.

Follow-up, 2026-04-30 UTC: the powered hub/keyboard topology was proven under
stock Android: the Pixel charged through the hub and accepted USB keyboard
typing. The attended D4 rerun
`/home/ccheever/expose-build/images/pixel-d4-card0-keyboard-observe-nohandoff-001/run-20260430T091950Z-attended-d4-keyboard-hub.summary.txt`
with post-restore evidence
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260430T094739Z`
did not reach the visible D4 renderer; the human-observed screen stayed on the
colored Google `G`, briefly showed a bootloader-like warning screen with a
yellow exclamation point, returned to the `G`, and never showed
`EXPOSE`/rainbow stripes. The recovery watcher later caught fastboot, restored
stock `init_boot_b`, and stock Android returned on slot `_b` with
`sys.boot_completed=1`.

Interpretation: this is a display/pre-keyboard regression in the first D4 RC,
not a keyboard failure. The likely trigger is pre-DRM USB host-role forcing.
Builder 1 produced the safer after-DRM artifact
`pixel-d4-card0-keyboard-afterdrm-nohandoff-001`
(`sha256=b41c1eb4b8e39e656220bff40a068853f3b3105e24a4fd0d67c37d8e50f0871c`,
build log
`sha256=60d929f3d0109f53db942b0977c2e3ebea442cd6b8440d6273ca1d97cf4497d1`).
This version preserves the known-good D3 visible commit before it attempts
Pixel host-role writes from inside the keyboard-observe loop. The next attended
run should keep Pixel on the build-machine cable until the D4 screen appears,
then move Pixel to the powered hub and press keys.

Follow-up, 2026-05-01 UTC: the attended after-DRM D4b run
`/home/ccheever/expose-build/images/pixel-d4-card0-keyboard-afterdrm-nohandoff-001/run-20260501T051134Z-attended-d4-keyboard-afterdrm.summary.txt`
with post-restore evidence
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260501T052149Z`
also stalled before the D4 renderer. The human-observed screen stayed on the
colored Google `G` for more than five minutes; the Pixel never showed
`EXPOSE`/rainbow stripes or keyboard-observe text and remained absent from
`build-machine` adb/fastboot/Google USB enumeration until a manual bootloader
chord returned fastboot at 473 seconds. The runner restored stock `init_boot_b`;
an explicit serial-pinned `fastboot reboot` was needed after restore, and stock
Android returned with `sys.boot_completed=1`.

Interpretation: the after-DRM artifact preserved the restore path but did not
reach the keyboard phase. Do not rerun it unchanged. The next Pixel D4 move
should narrow the D3-to-D4b display/pre-keyboard regression with a smaller delta
or earlier breadcrumbs before attempting host-role or evdev keyboard work.

Rebuild, 2026-05-01 UTC: the display-first D4c artifact
`pixel-d4-card0-keyboard-displayfirst-nohandoff-001`
(`sha256=0afd9792a6c4c3ce783b008481ac50aae59cb106971909e6bc93d79ef672d01b`,
build log
`sha256=5860d16d3bdbeb4fb8a2e56f32ff738f4818ee40ec57f6fa2cc90b8e02e57ddf`)
uses `keyboard-observe-display-first` with `stage0_seconds=120`,
`control_seconds=360`, and `keyboard_host_force_delay_seconds=8`. It renders
the D4 keyboard-observe surface first, displays `HOST WAIT <n>` during the
initial delay, and only then starts the existing Pixel host-role writes from
inside the evdev observation loop. The next attended run should keep Pixel on
the build-machine cable until that screen appears, then move Pixel to the
powered hub and press keys.

Attended result, 2026-05-01 UTC: the display-first D4c run
`/home/ccheever/expose-build/images/pixel-d4-card0-keyboard-displayfirst-nohandoff-001/run-20260501T054717Z-attended-d4-keyboard-displayfirst.summary.txt`
with post-restore evidence
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260501T055655Z`
reached the `EXPOSE D4 KBD` screen. The operator moved Pixel to the powered hub
and typed on the keyboard, but the screen stayed at `ROLE 1 SYS 1 OPEN 1` and
`EVENTS 0 LAST 0 0 NONE`. Pixel later returned to fastboot after manual
bootloader guidance at 533 seconds; the runner restored stock `init_boot_b`,
rebooted, and stock Android returned on slot `_b` with `sys.boot_completed=1`.

Interpretation: display-first D4c fixes the immediate D3-to-D4 renderer
regression, but does not prove keyboard input. The next Pixel D4 move should
keep this display-first sequencing and add on-screen USB host diagnostics for
the Type-C role, DWC3/xHCI binding, USB device enumeration, HID, and evdev
counts before another keyboard-only proof attempt.

USB diagnostic follow-up, 2026-05-01 UTC: the display-first USB diagnostic
artifact `pixel-d4-card0-keyboard-usbdiag-displayfirst-nohandoff-001`
(`sha256=b21849e73788f298442ca6dc9a26b9ad7453d930ab2d98eb8e29a00b627ac773`,
build log
`sha256=5dab7fe96a67d86215e25753699187e7d76bd76e7e20a9b86ac884c2d4e5684d`)
used `keyboard-usbdiag-display-first`, `stage0_seconds=120`,
`control_seconds=420`, and `keyboard_host_force_delay_seconds=30`. The
attended run
`/home/ccheever/expose-build/images/pixel-d4-card0-keyboard-usbdiag-displayfirst-nohandoff-001/run-20260501T061334Z-attended-d4-keyboard-usbdiag-displayfirst.summary.txt`
with post-restore evidence
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260501T062405Z`
reached the `EXPOSE D4 USB` screen. The operator moved Pixel to the powered hub
and tried both keyboards; the displayed USB/HID/event counts did not change.
The photo was not fully legible, but it showed USB/HID/EV remaining at zero
with only the pre-existing/open input state. Unplugging the hub made the display
go black; plugging Pixel back into the build-machine cable brought the
`EXPOSE D4 USB` screen back. Manual bootloader guidance was needed after the
control window; the runner restored stock `init_boot_b`, rebooted, and stock
Android returned on slot `_b` with `sys.boot_completed=1`.

Interpretation: Pixel D4 is now past the renderer gate and blocked in Type-C /
USB host bring-up. The next Pixel D4 probe should make the role/power state
larger and more legible on screen and isolate whether `c450000.usb3`,
`c400000.dwc3`, `c410000.usb_phy`, and the TCPC/role-switch path are bound and
in host mode before expecting hub HID enumeration.

Type-C/power diagnostic follow-up, 2026-05-01 UTC: the larger display-first
power probe `pixel-d4-card0-typec-power-displayfirst-nohandoff-001`
(`sha256=2a3af0945a38224931a31f6df5bb266f1b40d4af8eb7441e9ca0ea6098d55f61`,
build log
`sha256=870f5687dada0d16288cfb0a96bf2e7eda82cbf9e3c85ccfad2c44d473972b41`)
used `typec-power-display-first` and rendered `EXPOSE D4 PWR`. The attended run
`/home/ccheever/expose-build/images/pixel-d4-card0-typec-power-displayfirst-nohandoff-001/run-20260501T063641Z-attended-d4-typec-power-displayfirst.summary.txt`
with post-restore evidence
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260501T064713Z`
again produced no visible keyboard/USB event movement after Pixel moved to the
powered hub and both keyboards were pressed. The phone then went black, entered
a restart loop, and returned to D4; after it was moved back to the build-machine
cable the runner caught fastboot, restored stock `init_boot_b`, rebooted, and
stock Android returned with `sys.boot_completed=1`. The host poll's persistent
`1d6b:0104` entry was a separate bench HID/storage gadget, not Pixel.

Observe-only follow-up, 2026-05-01 UTC:
`pixel-d4-card0-typec-power-observe-displayfirst-nohandoff-001`
(`sha256=a5304ce77bc3297ba6e9ac9ff42866452af521e0de6cf5950a2e37fa5da0e302`,
build log
`sha256=9e41163776cfc4dbc98b874486c70f08624adcbbc7e189ec567d559c8395439e`)
used `typec-power-observe-display-first`, which keeps the D4 power screen in
`WAIT` for the full hold and suppresses role writes. The attended run
`/home/ccheever/expose-build/images/pixel-d4-card0-typec-power-observe-displayfirst-nohandoff-001/run-20260501T065030Z-attended-d4-typec-power-observe-displayfirst.summary.txt`
with post-restore evidence
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260501T071042Z`
reached the screen, was moved to the hub, and still showed no visible reaction
to either keyboard. After the hold expired, Pixel was moved back to the
build-machine cable; the runner caught fastboot, restored stock `init_boot_b`,
and Android returned with `sys.boot_completed=1`.

Interpretation: the forced host-role writes are likely destabilizing under the
hub topology, but removing them does not make the keyboard enumerate. Do not
repeat blanket writes to every Pixel role switch. The next D4 run should be a
named-delta role/power action derived from a stock-Android working hub capture,
or a stage0 probe that makes the exact stock-vs-stage0 `c450000.usb3`,
`c400000.dwc3`, `c410000.usb_phy`, TCPC, and power-supply differences readable
before attempting another HID proof.

Stock Android working-hub capture, 2026-05-01 UTC: wireless ADB over
`192.168.1.30:5555` stayed connected after Pixel moved from the build-machine
cable to the powered hub, and the operator confirmed both hub keyboards typed
in Android. Evidence is
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-hub-state/20260501T072211Z`.
The decisive stock state is `dumpsys usb` `port0 current_mode=dfp`,
`power_role=source`, `data_role=host`; sysfs agrees with
`/sys/class/typec/port0/data_role` as `[host] device` and
`/sys/class/typec/port0/power_role` as `[source] sink`. The working hub path is
`/sys/devices/platform/simple_usb_bus/c450000.usb3/c400000.dwc3/xhci-hcd.6.auto`
with `usb1`/`usb2`, five `hidraw` nodes, and input events 3 through 9. Raw input
inventory confirms `HID Keyboard HID Keyboard` (`04b4:0510`) on events 3/4 and
`Yiancar-Designs NK87` (`8968:4e4c`) keyboard/control/mouse functions on events
5-9. The next Pixel D4 build should request this named Type-C state first
(`port0 data_role=host`, `port0 power_role=source`) and wait for
`xhci-hcd.6.auto` before trying any broader role-switch writes.

A second stock Android working-hub capture was taken from the local Mac after
the build-machine SSH path dropped while Pixel remained on the powered hub.
Evidence is
`/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-hub-state/20260501T100704Z`,
using the same wireless ADB transport. The operator confirmed the white Dell
keyboard typed in Android and pressed `n`, `u`, `l`, and Caps Lock during the
capture. This bundle confirmed `port0 current_mode=dfp`, `power_role=source`,
and `data_role=host`; `getevent -il` showed Dell KB216 keyboard events 3-5
(`413c:2113`) and NK87 events 6-10 (`8968:4e4c`). It also makes the current
stage0 gap sharper: the working stock system has `/sys/module` entries for the
generic USB/HID core (`usbcore`, `xhci_hcd`, `usbhid`, `hid_generic`), but a
live ADB check found no matching loadable `.ko` files in the stock module
directories and those names did not appear in `/proc/modules`. Treat them as
built-in kernel support, not missing module-list entries. The next D4 delta
should focus on the Pixel-specific `xhci_goog_dma`, `dwc3_google`,
`google_usb_phy`, `google_eusb2_repeater`, `google_role_sw`, and MAX77759/TCPCI
path that creates the `xhci-hcd.6.auto` child and emits USB/HID uevents against
that generic core.

Stock-role named-delta follow-up, 2026-05-01 UTC:
`pixel-d4-card0-typec-stockrole-displayfirst-nohandoff-001`
(`sha256=0187ff9ab9232d0401249a35216c71b0ad9f452b73ff012a6260ae700a0d9fd6`,
build log
`sha256=2308c71623520264dbe2ab9ed2837d670c80ab04166f845584611a000ec5ed67`)
used `typec-stock-role-display-first` and
`src/phase0/nothing-builtin-init/payload/expose-drm-pixel-card0-typec-stock-role-display-first.rc`.
The payload keeps display-first D4 sequencing, then unbinds the Expose gadget
and requests only the stock Android `port0` roles:
`/sys/class/typec/port0/power_role=source` and
`/sys/class/typec/port0/data_role=host`. It also makes `port0` roles and
`xhci-hcd.6.auto` presence visible on the D4 power screen. The attended run
`/home/ccheever/expose-build/images/pixel-d4-card0-typec-stockrole-displayfirst-nohandoff-001/run-20260501T074520Z-attended-d4-typec-stockrole-displayfirst.summary.txt`
(`sha256=616ef883ff96ebed972d7c70536ff34ec085e87a7f162724e76baf9f56997baf`;
poll log
`sha256=e8b4b65230d81e64b2f4c6e306e4885283b8032538984b0553912baf9d138fa0`)
reached `EXPOSE D4 PWR`; Pixel was moved to the powered hub; pressing Caps Lock
produced no Pixel display change and no keyboard Caps Lock LED response. After
Pixel returned to the build-machine cable, the runner caught fastboot, restored
factory `init_boot_b`, rebooted, and verified stock Android with
`sys.boot_completed=1`; post-restore evidence is
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260501T075551Z`.

Interpretation: the exact stock `port0` role request alone is insufficient in
stage0. Keep avoiding blanket Pixel role-switch writes, but the next D4 probe
must add one concrete Android-side delta beyond `port0` roles: TCPC/VBUS source
bring-up, `c400000.dwc3` child xHCI registration, or the stock module/init/uevent
ordering that creates `xhci-hcd.6.auto`, `usb1`/`usb2`, `hidraw`, and keyboard
input events.

Type-C ladder follow-up, 2026-05-01 UTC:
`pixel-d4-card0-typec-ladder-displayfirst-nohandoff-001`
(`sha256=6bdef7cf10bf56e5ff9784c99afd984337134020596e77be280f6ce5d1914b8e`,
build log
`sha256=462e30ecee9606b53ca7d3d49bc1050dc1db056b551cafe0923b59443ae9ed5b`)
used `typec-ladder-display-first` and
`src/phase0/nothing-builtin-init/payload/expose-drm-pixel-card0-typec-ladder-display-first.rc`.
The ladder spends 15 seconds each on cumulative steps `L0 GADGET-OFF`,
`L1 PORT0`, `L2 TCPC`, `L3 C450`, `L4 C400`, and `L5 C410`, while keeping the
D4 power screen visible. The attended run
`/home/ccheever/expose-build/images/pixel-d4-card0-typec-ladder-displayfirst-nohandoff-001/run-20260501T080514Z-attended-d4-typec-ladder-displayfirst.summary.txt`
(`sha256=b796199799d91f0d294fe335b6254b1b6d6def6c1ebdda3ba60b7603bab4d42f`;
poll log
`sha256=2f343a8579ff04141b17e06b5c88a021a05a446ac25c149deb2f9380a91235a9`)
completed and restored stock Android with post-restore evidence at
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260501T081546Z`.
No operator readback/photo of the ladder counters was captured before restore,
the build-machine poll did not see Pixel USB while stage0 ran, and post-restore
retained no stage0 marker lines (`postrestore_expose_stage0_last_count=0`).

Interpretation: the ladder image is recovery-safe, but the run is not a useful
ladder result without either a human screen readback or a durable stage0 marker
sink for the same per-step counters.

Type-C ladder readback rerun, 2026-05-01 UTC: the same artifact was rerun as
`/home/ccheever/expose-build/images/pixel-d4-card0-typec-ladder-displayfirst-nohandoff-001/run-20260501T082354Z-attended-d4-typec-ladder-rerun-readback.summary.txt`
(`sha256=03377b30d3dbdfe6af6f1e22eaa31c1980c8306a97ebb781f95edd7063f033d4`;
poll log
`sha256=eff3bd6da43b3e43f56a67ae2b50181cd5e99862553274f2b5666210147e09e2`).
The operator confirmed `EXPOSE D4 PWR`, moved Pixel to the hub, and pressed Caps
Lock. The Pixel display did not visibly respond and the keyboard Caps Lock LED
did not light. No readable per-step `L*`/Type-C/xHCI/USB/HID/event counter
readback was captured before restore, so the rerun still does not localize the
failing ladder step. The runner restored factory `init_boot_b`, rebooted, and
verified stock Android with post-restore evidence at
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260501T083043Z`.

Interpretation: the full ladder as operated still did not produce visible
keyboard LED feedback. The next Pixel D4 engineering move should add a durable
stage0 sink for the same per-step counters before spending another attended run
on visual readback.

### Progress note: Pixel Type-C ladder durable stage0 sink, 2026-05-01

The next D4 artifact now has a retained evidence path for the Type-C ladder
state. `typec-ladder-display-first` unmounts the read-only
`/expose-control-metadata` view, mounts `/dev/block/by-name/metadata` read-write
as F2FS at `/expose-metadata`, and lets the keyboard observer atomically update:

```text
/expose-metadata/aconfig/boot/expose-pixel-d4-typec-ladder-live.txt
```

The file is deliberately placed under `/metadata/aconfig/boot` because stock
Android mounts `/metadata` and unprivileged `adb shell` can read that subtree
after restore, while `/metadata` itself is not listable by shell. The marker is
small, line-oriented, and shell-readable. It records the ladder step/name,
remaining host-delay window, role-write count, Type-C roles, Pixel USB role
switch and driver presence, xHCI presence, USB/HID/input counts, keyboard event
state, LED-toggle result, USB/TCPM power-supply state, and battery status. The
observer writes it during the first few seconds, then every five seconds, and
immediately after any `EV_KEY` event.

The payload RC reads the marker back into `/tmp/expose-control` if the D4 loop
returns normally, but the important path is post-restore capture:
`scripts/run-pixel-10-pro-xl-d1b-prekeyboard-probe.sh` now passes the marker
path to `scripts/collect-pixel-10-pro-xl-probe-evidence.sh`, which captures
`durable-stage0-marker.txt` and summarizes the key fields as
`postrestore_durable_stage0_marker_compact`. This is now the required evidence
channel for the next attended D4 ladder run before spending another session on a
TCPC/VBUS or xHCI registration delta.

First attended run, 2026-05-01 UTC:
`pixel-d4-card0-typec-ladder-durable-displayfirst-nohandoff-001`
(`init_boot.img`
`sha256=0ac38fb78a57f0a0154a004b1f39aec86f9dc60ed06e1aaad1acf517d070f513`,
build log
`sha256=15835f0f4d0a7b2a173c81231483ae34b650a0c52470b2dd520479854e8109c9`)
ran as
`/home/ccheever/expose-build/images/pixel-d4-card0-typec-ladder-durable-displayfirst-nohandoff-001/run-20260501T084815Z-attended-d4-typec-ladder-durable.summary.txt`
(`sha256=d39a3c5a0af5672182934b110c6b7884478077eaa5e3814f7576a5de97fa3f01`;
poll log
`sha256=fa3d9afc70ff02c5f6857720465208b62b81d777f4c1f2e92928a85b622bfdcd`).
The runner caught Pixel in fastboot after 587 seconds, restored factory
`init_boot_b`, rebooted, and captured post-restore evidence at
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260501T085850Z`.
The marker file did exist after restore, but Android reported it as
`u:object_r:unlabeled:s0`; unprivileged `adb shell` was denied `getattr` and
`read` on `/metadata/aconfig/boot/expose-pixel-d4-typec-ladder-live.txt`.

Follow-up build, 2026-05-01 UTC:
`pixel-d4-card0-typec-ladder-durable-displayfirst-nohandoff-002`
(`init_boot.img`
`sha256=43b73bc7204147dbcc4c8c4cc2845ea37f1114510f030b6638016bb389a65341`,
build log
`sha256=ef59070a9f7c6c7677d4f1def2f6d310803f11eebc902a3dd02d14414930ef4b`)
keeps the same ladder and metadata path, but labels the temporary marker file
with `u:object_r:aconfig_storage_metadata_file:s0` before the atomic rename.
That is the same SELinux context stock Android shows for neighboring
`/metadata/aconfig/boot/*.info` and `*.val` files. The next attended ladder run
should use `-002`; the stale unlabeled `-001` marker is expected to be replaced
by the next stage0 write.

Second attended run, 2026-05-01 UTC: `-002` ran as
`/home/ccheever/expose-build/images/pixel-d4-card0-typec-ladder-durable-displayfirst-nohandoff-002/run-20260501T091444Z-attended-d4-typec-ladder-durable.summary.txt`
(`sha256=93aaaf8309cb41bb7316907e58772f0b311e1b11a4efff48b0340f168dae132f`;
poll log
`sha256=3cfe0e71cd7ff503df6ff97c26bbc80c894c55c4772a1376ef7cad88d5d901d1`).
The operator moved Pixel to the powered hub during the D4 screen, pressed Caps
Lock and normal keys on both keyboards, and observed no Caps Lock LED response
and no visible counter increments. The runner caught Pixel in fastboot at 587
seconds, restored stock `init_boot_b`, and captured post-restore evidence at
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260501T092515Z`.
The post-restore collector successfully read the durable marker with the stock
aconfig SELinux context, proving the path is recoverable, but the retained state
was only `elapsed=1`, `host_delay_remaining=44`, `ladder_step=0`,
`ladder_name=GADGET-OFF`, `usb_counts=0/0/0`, `hidraw_entries=0`, and
`key_events=0`. Combined with the operator's "counters not counting" note, this
suggests the repeated atomic/xattr/fsync marker update path itself can stall the
D4 loop early.

Follow-up build, 2026-05-01 UTC:
`pixel-d4-card0-typec-ladder-durable-displayfirst-nohandoff-003`
(`init_boot.img`
`sha256=9d74767e1bdfe212398296a8a667a4c63da354eb41b0c2cf50e1b35c33997208`,
build log
`sha256=da29e387b04a5b57d0d8c6aebd601e1d2cbe40598f0e76bf9537a4f64d19cb12`)
keeps the labeled initial marker replacement, then updates the existing marker
in place with `O_TRUNC` writes instead of repeating the xattr, rename, and fsync
sequence on every tick. The next attended ladder run should use `-003`; success
is a marker with an elapsed value beyond the host-delay window and a nonzero
ladder step, even if keyboard enumeration remains negative.

Third attended run, 2026-05-01 UTC: `-003` ran as
`/home/ccheever/expose-build/images/pixel-d4-card0-typec-ladder-durable-displayfirst-nohandoff-003/run-20260501T101850Z-attended-d4-typec-ladder-durable.summary.txt`
(`sha256=59facecf2366c415ec34ec40c0103edb572eebbabb66e0336526ed6ea63e89d4`;
poll log
`sha256=d85c98bb138b4fd65a6c2ff56d65dd0f50567ff95a9b2e07e0012cf138e8f14c`).
The runner caught Pixel fastboot at 588 seconds, restored stock `init_boot_b`,
rebooted, and captured post-restore evidence at
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260501T102922Z`.
Stock Android returned on slot `_b` with `sys.boot_completed=1`. The retained
durable marker was readable and hashed
`sha256=a3a4596e5275cce183f4d83028b2fdc74c0ac90e51c654e86cf7e9cbf38fc1a1`, but
it still recorded only `elapsed=1`, `host_delay_remaining=44`, `ladder_step=0`,
`ladder_name=GADGET-OFF`, `xhci=0/0`, `usb_counts=0/0/0`,
`hidraw_entries=0`, and `key_events=0`. The host poll saw no Pixel ADB during
stage0 and no Pixel-side HID/ACM evidence channel.

Interpretation: switching later marker updates to in-place writes did not clear
the early durable-marker stall. Do not spend the next attended run on another
same-shape metadata-live ladder. The next Pixel D4 artifact should either keep
the ladder on-screen-only and rely on human readback, or write only coarse
durable markers before/after the D4 loop. Once the loop is known to advance
without live metadata writes, resume one concrete Android-side delta beyond
`port0` roles: TCPC/VBUS source bring-up, `c400000.dwc3` child xHCI
registration, or stock module/init/uevent ordering that creates
`xhci-hcd.6.auto`, `usb1`/`usb2`, `hidraw`, and keyboard input events.

Follow-up build, 2026-05-01 UTC:
`pixel-d4-card0-typec-ladder-screenonly-displayfirst-nohandoff-004`
(`init_boot.img`
`sha256=3ddb51c5730d40e0df9f173e1ecd350f8af7b6d78e78c61bc2dfb5773a7de3d7`,
build log
`sha256=2d4b1c83a289325b08201ade691e9be02ebd2c8e4e538c3cd2e3cf5f93a5e6da`)
uses
`src/phase0/nothing-builtin-init/payload/expose-drm-pixel-card0-typec-ladder-screenonly-display-first.rc`.
It keeps the display-first Type-C ladder and the same `L0..L5` role steps, but
does not mount `/metadata` and sets the payload option
`keyboard_durable_markers=0`, so the D4 loop has no live durable marker writes.
The next attended run should use this artifact and rely on human screen readback
for elapsed time, ladder step, xHCI/USB/HID counters, and keyboard events. The
acceptance criterion is simply that the on-screen loop advances beyond the
first second and ladder step 0; keyboard enumeration can remain negative.

Attended result, 2026-05-01 UTC: the `-004` run used
`/home/ccheever/expose-build/images/pixel-d4-card0-typec-ladder-screenonly-displayfirst-nohandoff-004/run-20260501T104239Z-attended-d4-typec-ladder-screenonly.summary.txt`
(`sha256=a138e0a4497fc88bd7b1f6c2c628a88d59fe4e2d2bb0324d576345407b1ad5dc`;
poll log
`sha256=3c98cc24f63a408c9a3ac2682a3a12ee453814885a30bf257014b836b377ef28`).
The operator observed `EXPOSE D4 PWR WAIT` advancing to `L1`, which clears the
previous live-metadata `elapsed=1` stall as a pure display-loop problem. On the
powered hub, both keyboards and Caps Lock still produced no visible xHCI, USB,
HID, or event-counter movement. Pixel then rebooted back through the D4 loop.
The runner exhausted both the normal no-handoff wait and the recovery watch:
`no_handoff_fastboot_return=0`, `recovery_watch_after_timeout_return=0`,
`trap_restore_done=0`, and
`trap_restore_warning=no_adb_or_fastboot_target`.

Interpretation: the D4 loop should stay screen-only or use only coarse
pre/post-loop durable markers, but the next engineering blocker is recovery and
USB-role bring-up, not more metadata tuning. Before any next Pixel probe, force
Pixel into fastboot on `build-machine` and restore factory `init_boot_b`; then
continue with one concrete Android-side delta such as TCPC/VBUS source bring-up,
`c400000.dwc3` child xHCI registration, or the stock userspace/module ordering
that creates `xhci-hcd.6.auto`, `usb1`/`usb2`, `hidraw`, and keyboard input
events.

Manual recovery, 2026-05-01 UTC: after the attended runner timed out, the
operator reconnected Pixel to `build-machine` and fastboot appeared as serial
`58160DLCQ001ZL`. The factory `init_boot.img`
(`sha256=65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7`)
was flashed back to `init_boot_b`, then Pixel rebooted to stock Android:

```text
manual_restore_log=/home/ccheever/expose-build/images/pixel-d4-card0-typec-ladder-screenonly-displayfirst-nohandoff-004/manual-restore-20260501T110610Z.log
manual_restore_log_sha256=382709341bce4ddabea5a4d726f798bbb183270c7b0e541f6433e90311bcf378
postrestore_evidence=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260501T110703Z
postrestore_product=mustang
postrestore_slot=_b
postrestore_build_fingerprint=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
postrestore_boot_completed=1
```

### M1. Tensor kernel source build (cloud-builder only)

Goal: produce a Pixel kernel artifact from public sources on a Hetzner cloud
builder, with no phone interaction. `build-machine` remains the physical
phone-orchestration host, not the heavy-build target.

Tasks:

1. Identify the kernel source tag matching the current Pixel stock build `CP1A.260405.005` (the active stock reference per LLP 0108). Google publishes Pixel kernel sources at `kernel.googlesource.com`; the Tensor G5 / `laguna` tree is the relevant one.
2. Stage the source under `$HOME/expose-build/kernel/pixel-10-pro-xl/<tag>/` using the upstream workflow the tree expects.
3. Get the Google clang prebuilts and any other toolchain dependencies onto the selected Hetzner builder. Do not assume the Nothing `CLANG_DIR` layout is sufficient; record the Pixel build's actual toolchain contract.
4. Run an unmodified vendor build to confirm the toolchain works end-to-end. The artifact at this point is just "we can build *some* Tensor kernel image."
5. Capture the build command line, environment, source ref, toolchain version, output artifact names, image sizes, and `sha256` values into a Phase 0-style notes file under `docs/`.

Done when: `$HOME/expose-build/kernel/pixel-10-pro-xl/<tag>/out/` contains a Pixel kernel artifact the Hetzner builder produced from source, and the recipe is recorded.

### M2. Pixel/Kleaf built-in-initramfs builder

Goal: a `scripts/build-pixel-10-pro-xl-builtin-initramfs-boot-probe.sh` that produces a non-persistent Pixel `boot.img` containing a Tensor source-built kernel with `/expose-init` embedded through `CONFIG_INITRAMFS_SOURCE`.

This builder should reuse the **contract** of the Nothing builder, not blindly copy its implementation. The Nothing path assumes direct `make olddefconfig`, `scripts/config`, and `arch/arm64/boot/Image`; the Pixel path is expected to be Bazel/Kleaf-shaped and must have its own adapter.

Tasks:

1. Define the Pixel builder interface to match the Nothing artifact contract where useful: `LABEL`, `PROBE_TAG`, `OUTPUT_DIR`, built-in-initramfs manifest, `inputs.txt`, `manifest.txt`, `boot.img.sha256`, kernel build log, and source diff/config summary.
2. Add a Pixel/Tensor kernel adapter that answers these questions explicitly:
   - how `CONFIG_INITRAMFS_SOURCE` is injected into the Pixel build
   - which Pixel build target produces the bootable kernel payload
   - whether the output is `Image`, `Image.lz4`, or another artifact
   - how KMI/vendor expectations are preserved or intentionally changed
3. Reuse `src/phase0/nothing-builtin-init/expose-init.c` and `payload/expose-tool.c` unmodified for the first build. Compile the native userspace binaries with the Tensor/AArch64 toolchain used by the Pixel kernel path.
4. Package the source-built kernel into the staged `CP1A.260405.005` Pixel `boot.img` container using the footer-aware recipe from LLP 0108: preserve stock header fields and append an unsigned AVB hash footer with the stock partition size, rollback index, salt, and `com.android.build.boot.*` properties.
5. Output to `$HOME/expose-build/firmware/pixel-10-pro-xl/probe-images/<label>/boot.img` and record the resulting size and `sha256`.

Done when: a Pixel `boot.img` exists on disk that contains a Tensor source-built kernel with `/expose-init` embedded as a built-in initramfs payload, and the manifest proves both the kernel artifact and the initramfs manifest are known inputs.

If this milestone needs `expose-init.c` to change to compile for Tensor, that is the first portability finding. Capture the diff and the reason in a `docs/` note before continuing. Do not refactor the shared stage0 tree yet.

### M3. Evidence and runner contract update

Goal: make the Pixel evidence path first-class for the source-kernel built-in-initramfs lane before the phone session starts.

Tasks:

1. Update the Pixel runner/evidence contract so it records:
   - `EXPOSE-BUILTIN-NATIVE-INIT` and `EXPOSE-STAGE0` logcat lines
   - current and previous-boot logcat captures when the device exposes `logcat -L`
   - source-kernel `/proc/version` marker
   - `/proc/cmdline` with `rdinit=/expose-init init=/expose-init`
   - probe label, boot image path, and boot image `sha256`
   - fastboot-visible failure capture instructions if Android does not return
2. Keep `EXPECTED_FASTBOOT_PRODUCT=mustang` and serial pinning mandatory when more than one Android/fastboot target is attached.
3. Treat absence of same-boot evidence as an inconclusive run, not as success.

Done when: the phone-side P1 acceptance criteria can be checked from a single Pixel evidence bundle and the build manifest.

## Phone-Side Workstream

Phone interaction is bounded and only happens when there is a concrete artifact from M2 to test. Each phone session is a single round-trip.

### P1. First Pixel source-kernel built-in-initramfs handoff

Preconditions:

- M2 has produced a `boot.img`
- M3 has updated the evidence contract for built-in-initramfs markers
- The Pixel is in unlocked, restored stock state per LLP 0108
- `fastboot` sees the device, with `ANDROID_SERIAL` or `FASTBOOT_SERIAL` pinned if any other device is attached

Steps:

1. Build the most conservative evidence-preserving image: native `/expose-init` enters, writes `EXPOSE-BUILTIN-NATIVE-INIT` markers, and immediately `execve`s stock `/init`. No stage0 dwell, no storage probe, no vendor-module loading, no control-plane payload.
2. `fastboot boot <image>` with the M2 artifact.
3. Wait for Android to return and reach `sys.boot_completed=1`.
4. Capture probe evidence using the Pixel evidence bundle contract from M3.
5. Confirm stock Android returns and verified-boot state is the expected `orange` (unlocked) / not `red`.

Acceptance:

- same-boot evidence shows the source-kernel marker in `/proc/version`
- logcat contains `EXPOSE-BUILTIN-NATIVE-INIT` entry and handoff markers
- `/proc/cmdline` shows `rdinit=/expose-init init=/expose-init`
- Android returns with the stock system fingerprint and expected slot state

Outcomes:

- **Markers present and stock returns under the source kernel:** built-in-initramfs stage0 entry is proven on Tensor.
- **Stock returns but markers are absent:** inconclusive. Check whether the source kernel actually booted, whether log retention filtered the evidence, or whether the boot chain ignored the built-in initramfs path.
- **Does not return to Android but remains fastboot-visible:** capture bootloader state before retrying.
- **Falls below fastboot visibility:** stop the Pixel workstream and recover through the LLP 0108 recovery ladder.

### P2. Basic lifecycle parity probes

Once P1 succeeds, walk only the lifecycle modes that do not depend on Tensor storage/module bring-up:

- short dwell-then-handoff (`NATIVE_INIT_STAGE0_DWELL_HANDOFF=1`, default to the short Nothing-proven dwell rather than 20 seconds)
- poll handoff without storage/control-plane expectations (`NATIVE_INIT_STAGE0_POLL_HANDOFF=1`)
- explicit-dev substrate (`NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`) if the prior poll indicates `/dev` behavior needs the same isolation Nothing needed

Each mode produces an evidence bundle with source-kernel `/proc/version`, retained native PID 1 markers, cleanup markers, stock handoff, and clean Android return.

Do not run no-handoff dwell as part of P2 unless P4's durable evidence requirement has already been satisfied. A clean reboot without same-boot markers is not enough to prove what stage0 did.

### P3. Tensor storage and module frontier

Only after P1 and the basic P2 handoff probes succeed should the Pixel path ask whether the Nothing storage/control-plane sequence ports to Tensor.

Tasks:

1. Determine whether `/dev/block/by-name` appears before stock init without Pixel vendor-module loading.
2. If not, inspect the Pixel `vendor_boot` / vendor ramdisk module layout and define a Tensor module-loading milestone rather than reusing the Nothing module list mechanically.
3. If a module load list is required, document the module source, `modules.load` / `modules.dep` shape, dependency strategy, and failure mode before running it on hardware.
4. Once real by-name storage exists, test read-only boot-chain inspection and a read-only metadata mount using Pixel-safe partition names.

Control-plane and payload probes are gated on this milestone. They are not basic lifecycle parity tests.

Done when: the workstream can say either:

- Tensor stage0 storage is available without Pixel module loading, or
- Tensor stage0 storage requires a Pixel-specific module path that has its own documented plan, or
- Tensor storage bring-up is not worth pursuing in this bounded workstream.

### P4. No-handoff dwell or self-contained session (optional)

No-handoff Pixel probes are optional and only happen if there is a durable evidence channel that does not depend on same-boot Android logcat.

Acceptable evidence channels include:

- proven pstore/ramoops retention for the source-kernel Pixel lane
- a demonstrated serial/debug accessory path
- a deliberately scoped read-only storage evidence write that has its own risk review

Without one of those, no-handoff dwell is an operational survivability test, not a stage0 correctness test, and should stay out of the main success path.

## Refactor Gate

Only refactor the shared stage0 tree after P1 proves that Pixel actually runs native `/expose-init` from a source-kernel built-in initramfs and returns under the source kernel.

Goal: identify what is genuinely device-agnostic in stage0 and what is Nothing-specific or Pixel-specific.

Tasks:

1. Diff the Nothing and Pixel builders to find what duplicated.
2. Move shared code into `src/phase0/builtin-init/` or similar only where the duplication is real and the hardware evidence supports the boundary.
3. Leave Nothing-specific glue in `src/phase0/nothing-builtin-init/` and Pixel-specific glue in `src/phase0/pixel-builtin-init/`.
4. Update both builder scripts to consume the shared source.
5. Both builders must continue to produce byte-identical or knowably-equivalent initramfs payload manifests to their pre-refactor versions.

Done when: both Nothing and Pixel build images from a shared `expose-init` core, and the boundary between shared code and per-device code is documented in the file layout itself.

If the diff turns out to be tiny (the device-specific surface is genuinely just build/packaging), the refactor may be unnecessary. Recording that is a valid outcome.

## Coordination With The Nothing Track

This workstream **must not** consume Nothing-track engineering attention. Concretely:

- M1, M2, and M3 are cloud-builder-only for builds and can run while the Nothing track does literally anything else. `build-machine` is reserved for physical Pixel `adb`/`fastboot` orchestration and evidence capture.
- P1 through P4 require focused operator time and a working Pixel. Schedule them when the Nothing track is between phone sessions, not during them.
- If `expose-init.c` is being actively modified for Nothing reasons, do not concurrently modify it for Pixel reasons. Either land Nothing first and rebase Pixel onto it, or vice versa. Keeping shared code stable is more important than keeping both tracks moving.
- If a portability finding suggests `expose-init.c` should change in a way that affects Nothing behavior, that change goes through the Nothing track's review, not around it.

If at any point this workstream starts to cost Nothing progress, park it. The Pixel does not have a deadline of its own.

## Done When

This workstream is "done" - meaning it has produced enough information to justify either continuing or parking - when:

1. M1 recipe is recorded and reproducible on a Hetzner cloud builder.
2. M2 produces a Pixel `boot.img` containing a source-built Tensor kernel with built-in `/expose-init`, with checksums recorded.
3. P1 has run at least once with an evidence bundle proving native `/expose-init` entry, source-kernel Android return, and stock handoff.
4. The repo has either:
   - a documented "stage0 entry is portable" finding, with any P2/P3 limits called out
   - a documented Tensor build/boot-chain portability failure with concrete next steps
   - a documented decision to park Pixel because the cost would pull focus from Nothing
5. If a refactor was performed, Nothing and Pixel builder outputs remain reviewably equivalent to the pre-refactor path for their respective devices.

If the answer is "stage0 entry is portable," the Pixel can sit idle until Expose has a real reason to come back to it (for example, when the security/TEE adapter from LLP 0105 Phase 3 needs a second device, or when the GPU question from LLP 0124 reopens). If the answer is "stage0 is not portable," that goes to the Nothing track as input to whatever the next stage0 design iteration is.

## Open Questions

1. Which exact Pixel kernel source tag matches `CP1A.260405.005`, and is the build reproducible from public sources alone?
2. What is the correct Tensor/Kleaf mechanism for injecting `CONFIG_INITRAMFS_SOURCE` without creating an unreviewable local build fork?
3. Which Pixel kernel artifact should replace the stock `boot.img` kernel payload, and does it need compression or signing treatment beyond the LLP 0108 footer-aware repack?
4. Does Pixel's verified-boot enforcement on an unlocked device with `fastboot boot` of a source-built kernel work with the footer-aware `boot.img` recipe, or does it require any persistent `vbmeta` change that would disqualify this as a pure transient probe?
5. Does same-boot Android logcat retain `EXPOSE-BUILTIN-NATIVE-INIT` markers on Pixel when `/expose-init` immediately hands off to stock `/init`?
6. Does Pixel require an `init_boot` / vendor-ramdisk-aware entrypoint strategy, such as a first-stage `/init` wrapper, because stock bootconfig's `init=/init` path wins over the `boot.img` cmdline `rdinit=/expose-init` append?
7. Does Tensor expose by-name storage before stock init without Pixel vendor-module loading?
8. If Tensor needs vendor-module loading, is the module dependency surface simple enough to keep in this bounded workstream?
9. After the first proven Pixel handoff, is the device-specific surface small enough that a third device target becomes a builder-only addition?
