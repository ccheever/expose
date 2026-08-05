# N-SILVER rung-1 build manifest

This is the host-side build contract for
`n-silver-rung1-exact-touch-v1`. **None of these build commands were run while
preparing this manifest.** The final run must bind all output hashes to the
source commit named by the execution profile.

## Required initramfs contents

| Runtime path | Producer/input | Requirement |
| --- | --- | --- |
| `/expose-init` | the D3 no-handoff source-kernel assembly | Same display/module/ACM behavior as `acm-163`; outer payload timeout at least 420 s |
| `/expose-tool` | current `expose-tool.c` | static AArch64; contains the three rung-1 commands |
| `/expose-rc` | rung-1 recipe | SHA-256 bound; mode `0644` |
| `/expose-drm-probe` | `drm-probe` | static `aarch64-unknown-linux-musl`, no `PT_INTERP` |
| `/expose-exact-native-host-gate` | Exact integration | static `aarch64-unknown-linux-musl`, no `PT_INTERP` |
| `/expose-extra-modules/expose_sgm_force_regulators.ko` | source-kernel external-module build | same helper/policy as D3 |
| `/expose-extra-modules/{panel_event_notifier,touchpanel_event_notify,hapticdrv,spi-msm-geni,bootinfo,ft3683g}.ko` | `2603231635` archive | exact hashes below; staged, not force-loaded |
| `/expose-focaltech-touch-modules.load` | tracked staging/load-order list | exact six entries below |

The D3 display module closure and load order remain an input. In particular,
`msm_drm` and the RM69260 panel must have completed before `/expose-tool`
inserts `ft3683g`.

`ft3683g.ko` is absent from N-SILVER's recovery `vendor_boot`; it lives in
`vendor_dlkm`. Therefore a builder that copies only the D3 recovery ramdisk
cannot make this run. It must explicitly copy `ft3683g.ko` from the extracted
`vendor_dlkm` archive into `/expose-extra-modules`. The three direct
dependencies—`panel_event_notifier`, `touchpanel_event_notify`, and
`bootinfo`—were already in the D3 recovery set; so were `hapticdrv` (the
`bootinfo` dependency) and `spi-msm-geni` (the SE8 bus supplier). They are
still staged here so the fixed loader can make and report an exact decision if
any one was not already present.

The `.load` file records the staged chain's dependency order; it must **not**
be appended to an early initramfs auto-load list. The payload-time command
consumes the same fixed order only after its hard `msm_drm` and
`card0-DSI-1` guards. Preloading `ft3683g` would reintroduce the missing-panel
notifier race this run is designed to exclude.

## Pinned inputs

Before building, fill these with absolute paths in a fresh external run root:

```sh
export EXPOSE_ROOT=/absolute/pristine/expose
export EXACT_ROOT=/absolute/pristine/exact-fc8775a
export EXPECTED_EXPOSE_COMMIT=<40-hex-reviewed-profile-commit>
export RUN_ROOT=/absolute/fresh/n-silver-rung1-build
export VENDOR_DLKM_MODULES=/absolute/FroggerPro_B4.1-260323-1635/vendor_dlkm/lib/modules
export KERNEL_BASE_DIR=/absolute/android-common-6.6-2025-07_r10
export KERNEL_OUT=/absolute/pinned-d3-kernel-out
export AARCH64_CC=/absolute/pinned/aarch64-linux-gnu-gcc
export MUSL_CC=/absolute/pinned/aarch64-linux-musl-gcc
```

Required source identities:

- Expose: the future clean 40-hex commit containing the complete profile tuple;
- Exact: `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f`, the admitted Exact
  identity already frozen by the native-host gate and verified locally to
  compile with this rung's name resolver;
- Rust/Cargo: `1.93.1` for the Exact integration, unless a newly reviewed
  profile freezes a replacement;
- kernel config, clang, ABI symbollist, module-signing certificate, stock boot
  container, and D3 display-module inputs: the same pinned tuple used for
  `acm-163`;
- module archive: `FroggerPro_B4.1-260323-1635`.

The build must refuse a dirty Expose or Exact root and record `git rev-parse
HEAD`, `git status --porcelain`, tool versions, and hashes before compilation.

## Leaf-artifact commands

Create a fresh output root and generate the external Exact integration
manifest without writing into either repository:

```sh
test ! -e "$RUN_ROOT"
mkdir -p "$RUN_ROOT/integration" "$RUN_ROOT/artifacts" "$RUN_ROOT/modules"
test -z "$(git -C "$EXPOSE_ROOT" status --porcelain --untracked-files=all)"
test -z "$(git -C "$EXACT_ROOT" status --porcelain --untracked-files=all)"
test "$(git -C "$EXPOSE_ROOT" rev-parse HEAD)" = "$EXPECTED_EXPOSE_COMMIT"
test "$(git -C "$EXACT_ROOT" rev-parse HEAD)" = \
    fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f
git -C "$EXPOSE_ROOT" rev-parse HEAD >"$RUN_ROOT/expose.commit"
git -C "$EXACT_ROOT" rev-parse HEAD >"$RUN_ROOT/exact.commit"
sed -e "s|{{EXPOSE_ROOT}}|$EXPOSE_ROOT|g" \
    -e "s|{{EXACT_ROOT}}|$EXACT_ROOT|g" \
    "$EXPOSE_ROOT/tools/exact-native-host/Cargo.integration.toml.in" \
    >"$RUN_ROOT/integration/Cargo.toml"
install -m 0644 "$EXPOSE_ROOT/tools/exact-native-host/Cargo.lock" \
    "$RUN_ROOT/integration/Cargo.lock"
```

Build the two static Rust executables offline:

```sh
CARGO_TARGET_DIR="$RUN_ROOT/exact-target" \
CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_LINKER="$MUSL_CC" \
    cargo +1.93.1 build --locked --offline --release \
    --target aarch64-unknown-linux-musl \
    --manifest-path "$RUN_ROOT/integration/Cargo.toml" \
    --bin expose-exact-native-host-gate
install -m 0755 \
    "$RUN_ROOT/exact-target/aarch64-unknown-linux-musl/release/expose-exact-native-host-gate" \
    "$RUN_ROOT/artifacts/expose-exact-native-host-gate"

CARGO_TARGET_DIR="$RUN_ROOT/drm-target" \
CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_LINKER="$MUSL_CC" \
    cargo +1.93.1 build --locked --offline --release \
    --target aarch64-unknown-linux-musl \
    --manifest-path "$EXPOSE_ROOT/Cargo.toml" \
    --package expose-backend-drm-linux-sys --bin drm-probe
install -m 0755 \
    "$RUN_ROOT/drm-target/aarch64-unknown-linux-musl/release/drm-probe" \
    "$RUN_ROOT/artifacts/expose-drm-probe"
```

Build the payload tool. This is a compile-only command; it does not execute a
payload or contact a device:

```sh
"$AARCH64_CC" -static -Os -s -Wall -Wextra \
    -DEXPOSE_ENABLE_PMSG_EVIDENCE=1 \
    -o "$RUN_ROOT/artifacts/expose-tool" \
    "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/payload/expose-tool.c"
```

Build the SGM helper against the exact D3 source-kernel output:

```sh
mkdir -p "$RUN_ROOT/sgm-module"
install -m 0644 \
    "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/modules/Makefile" \
    "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/modules/expose_sgm_force_regulators.c" \
    "$RUN_ROOT/sgm-module/"
make -C "$KERNEL_BASE_DIR" O="$KERNEL_OUT" ARCH=arm64 LLVM=1 LLVM_IAS=1 \
    M="$RUN_ROOT/sgm-module" modules
install -m 0644 \
    "$RUN_ROOT/sgm-module/expose_sgm_force_regulators.ko" \
    "$RUN_ROOT/modules/expose_sgm_force_regulators.ko"
```

Stage the exact vendor modules. The loop follows the tracked order and does
not call `insmod`, `modprobe`, or `finit_module`:

```sh
while IFS= read -r module; do
    test -n "$module"
    test -f "$VENDOR_DLKM_MODULES/$module"
    install -m 0644 "$VENDOR_DLKM_MODULES/$module" "$RUN_ROOT/modules/$module"
done <"$EXPOSE_ROOT/src/phase0/nothing-builtin-init/modules/expose-focaltech-touch-modules.load"
install -m 0644 \
    "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung1-n-silver-exact-touch-target.rc" \
    "$RUN_ROOT/artifacts/expose-rc"
install -m 0644 \
    "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/modules/expose-focaltech-touch-modules.load" \
    "$RUN_ROOT/artifacts/expose-focaltech-touch-modules.load"
```

Verify executable format and produce the leaf manifest:

```sh
file "$RUN_ROOT/artifacts/expose-tool" \
     "$RUN_ROOT/artifacts/expose-drm-probe" \
     "$RUN_ROOT/artifacts/expose-exact-native-host-gate" \
    >"$RUN_ROOT/artifacts/file.txt"
readelf -l "$RUN_ROOT/artifacts/expose-drm-probe" \
    >"$RUN_ROOT/artifacts/expose-drm-probe.readelf.txt"
readelf -l "$RUN_ROOT/artifacts/expose-exact-native-host-gate" \
    >"$RUN_ROOT/artifacts/expose-exact-native-host-gate.readelf.txt"
! grep -q 'Requesting program interpreter' \
    "$RUN_ROOT/artifacts/expose-drm-probe.readelf.txt"
! grep -q 'Requesting program interpreter' \
    "$RUN_ROOT/artifacts/expose-exact-native-host-gate.readelf.txt"
sha256sum "$RUN_ROOT"/artifacts/* "$RUN_ROOT"/modules/*.ko \
    >"$RUN_ROOT/leaf-artifacts.sha256"
```

## Fixed vendor-module identities

The staged bytes must match all six rows:

| Module | Bytes | SHA-256 |
| --- | ---: | --- |
| `panel_event_notifier.ko` | 16,312 | `9b4150523440efbf05364d613a4bb2701f16f2a502f259275a818cb5a084cb05` |
| `touchpanel_event_notify.ko` | 12,608 | `ac515744a3034c3798dc3afede00b98d04cc73caedfa419a1534cfff04e116fe` |
| `hapticdrv.ko` | 151,672 | `1b7acb4263e94801f61ee55e77b0565bc65e5056235a81aca78c158b17d4799a` |
| `spi-msm-geni.ko` | 119,192 | `d72822dd8102cad2b9a0a98e9d8e4154898835f7e27a5d24332fa4178b4ce0fd` |
| `bootinfo.ko` | 53,448 | `9e2ac3bfbbec139365ce49d19faefddff5ca67d99d226d9a645c158fb11495ba` |
| `ft3683g.ko` | 502,384 | `182cda93a804fa774818de776f602c9105641cdc71c134b82a4fac201b60f600` |

Fail the build unless the staged files match the table:

```sh
test "$(stat -c '%s' "$RUN_ROOT/modules/panel_event_notifier.ko")" = 16312
test "$(sha256sum "$RUN_ROOT/modules/panel_event_notifier.ko" | awk '{print $1}')" = 9b4150523440efbf05364d613a4bb2701f16f2a502f259275a818cb5a084cb05
test "$(stat -c '%s' "$RUN_ROOT/modules/touchpanel_event_notify.ko")" = 12608
test "$(sha256sum "$RUN_ROOT/modules/touchpanel_event_notify.ko" | awk '{print $1}')" = ac515744a3034c3798dc3afede00b98d04cc73caedfa419a1534cfff04e116fe
test "$(stat -c '%s' "$RUN_ROOT/modules/hapticdrv.ko")" = 151672
test "$(sha256sum "$RUN_ROOT/modules/hapticdrv.ko" | awk '{print $1}')" = 1b7acb4263e94801f61ee55e77b0565bc65e5056235a81aca78c158b17d4799a
test "$(stat -c '%s' "$RUN_ROOT/modules/spi-msm-geni.ko")" = 119192
test "$(sha256sum "$RUN_ROOT/modules/spi-msm-geni.ko" | awk '{print $1}')" = d72822dd8102cad2b9a0a98e9d8e4154898835f7e27a5d24332fa4178b4ce0fd
test "$(stat -c '%s' "$RUN_ROOT/modules/bootinfo.ko")" = 53448
test "$(sha256sum "$RUN_ROOT/modules/bootinfo.ko" | awk '{print $1}')" = 9e2ac3bfbbec139365ce49d19faefddff5ca67d99d226d9a645c158fb11495ba
test "$(stat -c '%s' "$RUN_ROOT/modules/ft3683g.ko")" = 502384
test "$(sha256sum "$RUN_ROOT/modules/ft3683g.ko" | awk '{print $1}')" = 182cda93a804fa774818de776f602c9105641cdc71c134b82a4fac201b60f600
```

## Final-image assembly boundary

The final artifact is one no-handoff, bootloader-returning `boot.img` whose
initramfs has the runtime paths above, the D3 display module closure, CDC ACM
evidence, and `STAGE0_CONTROL_SECONDS >= 420`. This ceiling covers the three
serialized hard readiness waits, both 45-second frame holds, the 90-second
attended-input window, the live DRM probe, and postmortem collection. The inner
runner uses a parent-death signal, so an outer timeout also kills its DRM/Exact
child rather than orphaning it.

This checkout cannot honestly give a current one-line producer for that image.
The present
`scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh` permanently
replaced the old retrying module loader with LLP 0137's stock-KMI transaction.
Its qualification mode forbids payloads; its creditable mode correctly rejects
the `2603231635`/`2601281407` mismatch. The D3 record points to its preserved
assembly workspace but that workspace is not on this host, and the repository
does not contain the exact `acm-163` assembler command.

Before scheduling the attended session, the build-machine owner must do one of
the following and freeze the resulting command in this profile:

1. recover and review the preserved `acm-163` assembly inputs, replace only
   the leaf artifacts listed here, and rebuild with the same pinned toolchain;
   or
2. add a new, explicitly noncredit, fail-closed D3-successor image assembler
   that stages this bundle without weakening LLP 0137's creditable path.

The completed image must then be unpacked/read back and proven to contain the
exact runtime paths and hashes. Merely copying the leaf artifacts is not a
boot-image result. This is a build-time blocker, not something to improvise
while the owner is standing at the phone.

<!-- @ref LLP 0118#artifact-provenance-rules — Vendor module bytes remain external build inputs and never enter tracked paths. -->
<!-- @ref LLP 0157#1-tappable-counter-with-haptic-feedback — The build binds real evdev input while preserving the D3 display path. -->
