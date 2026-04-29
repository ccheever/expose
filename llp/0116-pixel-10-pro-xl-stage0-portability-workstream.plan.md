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

M1 therefore stays open only for the Pixel/Tensor device-source question. Do not substitute Pixel 9 / Pixel 9a GS branches, Android Common branches, or the identified common-kernel tag as if any of them were proven Pixel 10 Pro XL device source. The repo now has `scripts/fetch-android-factory-boot-image.mjs`, `scripts/inspect-android-boot-kernel.sh`, and `scripts/setup-pixel-10-pro-xl-common-kernel-source.sh` for repeatable stock-kernel provenance, common-source checkout setup, and stamped common/GKI builds. The next build-machine decision is whether M2 waits for a real `mustang` / Tensor G5 device manifest or deliberately proceeds as a labeled common/GKI comparison artifact.

### Progress note: M2 common/GKI comparison artifact, 2026-04-28

The first M2 artifact is recorded in `docs/pixel-10-pro-xl-stage0-portability-m2-notes.md`. The repo now has `scripts/build-pixel-10-pro-xl-builtin-initramfs-boot-probe.sh`, which compiles the existing native `/expose-init`, injects a generated Kleaf defconfig fragment for `CONFIG_INITRAMFS_SOURCE`, builds the CP1A-matching public common/GKI kernel with `BUILD_NUMBER=14739656`, and repacks the CP1A stock `boot.img` with the generated `Image.lz4` while preserving the stock boot AVB footer metadata.

The build-machine artifact lives at `$HOME/expose-build/firmware/pixel-10-pro-xl/probe-images/pixel10xl-common-gki-builtin-initramfs-001/boot.img` and has SHA256 `38ee142ef6b41f0451727d3748b4a517a65bec25333f12d577d3270f1a536218`. Inspection confirms the stock-matching kernel release `6.6.102-android15-8-g6eb5b2a8c46b-ab14739656-4k` and embedded `CONFIG_INITRAMFS_SOURCE="/home/ccheever/expose-build/initramfs/pixel-10-pro-xl-pixel10xl-common-gki-builtin-initramfs-001/root"`.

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

### M1. Tensor kernel source build (build-machine only)

Goal: produce a locally-built Pixel kernel artifact from public sources, on `build-machine`, with no phone interaction.

Tasks:

1. Identify the kernel source tag matching the current Pixel stock build `CP1A.260405.005` (the active stock reference per LLP 0108). Google publishes Pixel kernel sources at `kernel.googlesource.com`; the Tensor G5 / `laguna` tree is the relevant one.
2. Stage the source under `$HOME/expose-build/kernel/pixel-10-pro-xl/<tag>/` using the upstream workflow the tree expects.
3. Get the Google clang prebuilts and any other toolchain dependencies onto the build machine. Do not assume the Nothing `CLANG_DIR` layout is sufficient; record the Pixel build's actual toolchain contract.
4. Run an unmodified vendor build to confirm the toolchain works end-to-end. The artifact at this point is just "we can build *some* Tensor kernel image."
5. Capture the build command line, environment, source ref, toolchain version, output artifact names, image sizes, and `sha256` values into a Phase 0-style notes file under `docs/`.

Done when: `$HOME/expose-build/kernel/pixel-10-pro-xl/<tag>/out/` contains a Pixel kernel artifact the build machine produced from source, and the recipe is recorded.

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

- M1, M2, and M3 are build-machine-only and can run while the Nothing track does literally anything else.
- P1 through P4 require focused operator time and a working Pixel. Schedule them when the Nothing track is between phone sessions, not during them.
- If `expose-init.c` is being actively modified for Nothing reasons, do not concurrently modify it for Pixel reasons. Either land Nothing first and rebase Pixel onto it, or vice versa. Keeping shared code stable is more important than keeping both tracks moving.
- If a portability finding suggests `expose-init.c` should change in a way that affects Nothing behavior, that change goes through the Nothing track's review, not around it.

If at any point this workstream starts to cost Nothing progress, park it. The Pixel does not have a deadline of its own.

## Done When

This workstream is "done" - meaning it has produced enough information to justify either continuing or parking - when:

1. M1 recipe is recorded and reproducible on `build-machine`.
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
