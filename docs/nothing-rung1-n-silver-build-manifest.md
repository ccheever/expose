# N-SILVER rung-1 build manifest

This is the host-side build contract for
`n-silver-rung1-exact-touch-v1`. **None of these build commands were run while
preparing this manifest.** The final run must bind all output hashes to the
source commit named by the execution profile.

The resumable implementation of this contract is
[`tools/run-nothing-rung1-unattended-build.sh`](../tools/run-nothing-rung1-unattended-build.sh),
with invocation and recovery instructions in
[`docs/nothing-rung1-unattended-build-operator-note.md`](./nothing-rung1-unattended-build-operator-note.md).
It is written to run detached on Hetzner Builder 2 and contains no device
operation.

For the first real build, the owner has authorized one explicit substitution:
the surviving `acm-151` kernel config and `abi_symbollist.raw` stand in for the
unavailable `acm-163` pair. The runner records their source/destination hashes
and a substitution evidence record. This exception does **not** permit a
missing D3 module list or D3 auxiliary plan, does not alter the assembler's
fail-closed checks, and does not widen the structural comparison policy. The
comparison report is the risk observer for the substituted tuple and is a
valid overnight deliverable even when it fails policy.

## Required initramfs contents

| Runtime path | Producer/input | Requirement |
| --- | --- | --- |
| `/dev`, `/proc`, `/sys` | explicit directory entries | root-owned mode `0755`; required mount points for devtmpfs, procfs, and sysfs |
| `/expose-init` | `tools/noncredit-boot-assembler/noncredit_init.c` | positive-marker PID-1 shim; ordered noncredit load with `finit_module(..., 0)`; execs `/expose-init-runtime` |
| `/expose-init-runtime` | current `expose-init.c` | no-handoff payload/CDC ACM runtime; **no** LLP 0137 loader define; payload timeout 420 s |
| `/expose-tool` | current `expose-tool.c` | static AArch64; contains the three rung-1 commands |
| `/expose-rc` | rung-1 recipe | SHA-256 bound; mode `0644` |
| `/expose-drm-probe` | `drm-probe` | static `aarch64-unknown-linux-musl`, no `PT_INTERP` |
| `/expose-exact-native-host-gate` | Exact integration | static `aarch64-unknown-linux-musl`, no `PT_INTERP` |
| `/expose-extra-modules/expose_sgm_force_regulators.ko` | source-kernel external-module build | same helper/policy as D3 |
| `/expose-extra-modules/{touchpanel_event_notify,spi-msm-geni,ft3683g}.ko` | `2603231635` archive | exact hashes below; staged touch delta, not force-loaded |
| `/expose-focaltech-touch-modules.load` | tracked staging/load-order list | exact three-entry delta below |

`/expose-modules.load` and the exact `/lib/modules/*.ko` inventory are declared
inputs. The list is ASCII TSV: filename, kernel module name, and arguments,
separated by exactly two tabs. The D3 display/USB module closure and load order
remain an input; they are not inferred from the archive and are not an LLP 0137
necessity audit. In particular,
`msm_drm` and the RM69260 panel must have completed before `/expose-tool`
inserts `ft3683g`.

The only non-module files permitted immediately under `/lib/modules` are the
fixed modprobe metadata allowlist: `modules.alias`, `modules.blocklist`,
`modules.dep`, `modules.load`, and `modules.softdep`. Any subset may be declared
as auxiliary inputs; any other path under the module root must still correspond
to an ordered `.ko` row or assembly fails.

`ft3683g.ko` is absent from N-SILVER's recovery `vendor_boot`; it lives in
`vendor_dlkm`. Therefore a builder that copies only the D3 recovery ramdisk
cannot make this run. It must explicitly copy `ft3683g.ko` from the extracted
`vendor_dlkm` archive into `/expose-extra-modules`. The early D3 closure already
supplies `panel_event_notifier`, `hapticdrv`, and `bootinfo`. The separate
payload-time delta therefore contains only `touchpanel_event_notify`,
`spi-msm-geni` (the SE8 bus supplier), and `ft3683g`.

The separate `/expose-focaltech-touch-modules.load` file records the staged
touch chain's dependency order; it must **not** be appended to the early D3
closure in `/expose-modules.load`. The payload-time command consumes the touch
list only after its hard `msm_drm` and `card0-DSI-1` guards. Preloading
`ft3683g` would reintroduce the missing-panel notifier race this run is designed
to exclude.

## Pinned inputs

Before building, fill these with absolute paths in a fresh external run root:

```sh
export EXPOSE_ROOT=/absolute/pristine/expose
export EXACT_ROOT=/absolute/pristine/exact-fc8775a
export EXPECTED_EXPOSE_COMMIT=<40-hex-reviewed-profile-commit>
export RUN_ROOT=/absolute/fresh/n-silver-rung1-build
export VENDOR_DLKM_MODULES=/absolute/FroggerPro_B4.1-260323-1635/vendor_dlkm/lib/modules
export KERNEL_BASE_DIR=/absolute/android-common-6.6-2025-07_r10
export KERNEL_OUT=/absolute/pinned-acm-151-kernel-out
export AARCH64_CC=/absolute/pinned/aarch64-linux-gnu-gcc
export MUSL_CC=/absolute/pinned/aarch64-linux-musl-gcc
export STOCK_BOOT=/absolute/pinned/reviewed-header-v4-stock-boot-container.img
export KERNEL_CONFIG=/absolute/pinned/acm-151-kernel.config
export ABI_SYMLIST=/absolute/pinned/acm-151-abi_symbollist.raw
export CLANG_DIR=/absolute/pinned/clang-r510928
export SYSTEM_TRUSTED_KEYS=/absolute/pinned/acm-163-stock-cert.pem
export D3_MODULE_LIST=/absolute/reviewed/expose-modules.tsv
export D3_MODULE_DIR=/absolute/materialized/d3-module-closure
export D3_AUX_INPUTS=/absolute/reviewed/d3-aux-initramfs-inputs.tsv
export NONCREDIT_BUILD_ROOT=/absolute/existing/expose-build-root
export GOLDEN_IMAGE=/home/ccheever/vblank-run/exactphone163.img
export MODULE_SIG_PROTECT=true
export KBUILD_BUILD_TIMESTAMP='Sat Aug 16 00:04:49 UTC 2025'
```

`D3_MODULE_LIST` is not recovered shell history. It is the reviewed ordered
runtime contract for the new image class, encoded as
`filename<TAB>module_name<TAB>arguments`. Each filename must resolve to one
plain file in `D3_MODULE_DIR`; the SGM helper row must name the newly built
helper and preserve its reviewed arguments. `D3_AUX_INPUTS` is zero or more
tab-separated `absolute-source`, `runtime-destination`, `mode` rows for
non-module D3 necessities such as firmware and the named modprobe metadata.
The reviewed file must exist but may be zero bytes. No row may point inside the
Expose checkout to vendor bytes. Missing either D3 review artifact is a build
blocker; the assembler will not derive or default it.

Required source identities:

- Expose: the future clean 40-hex commit containing the complete profile tuple;
- Exact: `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f`, the admitted Exact
  identity already frozen by the native-host gate and verified locally to
  compile with this rung's name resolver;
- Rust/Cargo: `1.93.1` for the Exact integration, unless a newly reviewed
  profile freezes a replacement;
- kernel commit `3637f4904cf55eb3e7eccb9d747d754a4e199740`, clang,
  module-signing certificate, stock boot container, and D3 display/USB module
  inputs: the reviewed tuple used for `acm-163`;
- kernel config and ABI symbollist: the owner-authorized `acm-151` substitutes,
  recorded by hash and assessed by the structural comparison rather than
  mislabeled as the missing `acm-163` review artifacts;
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

Build the ordinary stage0 runtime separately, with payload and CDC ACM but
without `EXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES`. The absence of that define
is load-bearing: this binary cannot enter the LLP 0137 qualification path.

```sh
"$AARCH64_CC" -static -Os -s -Wall -Wextra \
    -DEXPOSE_INIT_TAG='"n-silver-rung1-exact-touch-v1-noncredit"' \
    -DEXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF=1 \
    -DEXPOSE_ENABLE_STAGE0_EXIT_BOOTLOADER=1 \
    -DEXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE=1 \
    -DEXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE=1 \
    -DEXPOSE_ENABLE_STAGE0_EXPLICIT_DEV=1 \
    -DEXPOSE_ENABLE_STAGE0_STORAGE_PROBE=1 \
    -DEXPOSE_ENABLE_STAGE0_CONTROL_PLANE=1 \
    -DEXPOSE_ENABLE_STAGE0_USB_CONTROL=1 \
    -DEXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND=1 \
    -DEXPOSE_ENABLE_STAGE0_PAYLOAD=1 \
    -DEXPOSE_STAGE0_DWELL_SECONDS=10 \
    -DEXPOSE_STAGE0_CONTROL_SECONDS=420 \
    -DEXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS=0 \
    -o "$RUN_ROOT/artifacts/expose-init-runtime" \
    "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/expose-init.c"
```

Build the SGM helper against the copied, complete `acm-151` source-kernel
output used for the authorized substitute tuple:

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

Materialize the reviewed D3 module plan into a fresh directory. This is a byte
copy only; no module is inserted on the build host. The helper row deliberately
uses the just-built helper instead of an old staging-tree byte.

```sh
install -m 0444 "$D3_MODULE_LIST" "$RUN_ROOT/artifacts/expose-modules.load"
mkdir -p "$RUN_ROOT/d3-modules"
while IFS=$'\t' read -r filename module_name arguments; do
    test -n "$filename"
    test -n "$module_name"
    case "$filename" in
        expose_sgm_force_regulators.ko)
            source_module="$RUN_ROOT/modules/expose_sgm_force_regulators.ko"
            ;;
        *)
            source_module="$D3_MODULE_DIR/$filename"
            ;;
    esac
    test -f "$source_module"
    test ! -L "$source_module"
    install -m 0444 "$source_module" "$RUN_ROOT/d3-modules/$filename"
done <"$RUN_ROOT/artifacts/expose-modules.load"
export D3_MODULE_COUNT="$(wc -l <"$RUN_ROOT/artifacts/expose-modules.load" | tr -d ' ')"
export D3_MODULE_LIST_SHA256="$(sha256sum "$RUN_ROOT/artifacts/expose-modules.load" | awk '{print $1}')"
test "$D3_MODULE_COUNT" -ge 1
test "$D3_MODULE_COUNT" -le 4096
test "$(find "$RUN_ROOT/d3-modules" -maxdepth 1 -type f -name '*.ko' | wc -l | tr -d ' ')" = \
    "$D3_MODULE_COUNT"
sha256sum "$D3_MODULE_LIST" "$D3_AUX_INPUTS" \
    >"$RUN_ROOT/reviewed-input-plans.sha256"
```

Build the dedicated PID-1 shim only after the ordered list digest and count are
known. It logs the claim ceiling before insertion, loads the list with flags
`0`, and execs `/expose-init-runtime`. `MODULE_SIG_PROTECT` is a required
declaration, not a default.

```sh
case "$MODULE_SIG_PROTECT" in
    true) MODULE_SIG_PROTECT_INT=1 ;;
    false) MODULE_SIG_PROTECT_INT=0 ;;
    *) echo 'MODULE_SIG_PROTECT must be true or false' >&2; exit 1 ;;
esac
"$AARCH64_CC" -static -Os -s -Wall -Wextra \
    '-DEXPOSE_NONCREDIT_ARTIFACT_NAME="n-silver-rung1-exact-touch-v1-noncredit-diagnostic"' \
    '-DEXPOSE_NONCREDIT_MODULE_ARCHIVE_BUILD="2603231635"' \
    '-DEXPOSE_NONCREDIT_INSTALLED_BUILD="2601281407"' \
    '-DEXPOSE_NONCREDIT_BUILD_RELATION="mismatch-acknowledged"' \
    "-DEXPOSE_NONCREDIT_MODULE_LIST_SHA256=\"$D3_MODULE_LIST_SHA256\"" \
    "-DEXPOSE_NONCREDIT_MODULE_COUNT=$D3_MODULE_COUNT" \
    "-DEXPOSE_NONCREDIT_MODULE_SIG_PROTECT=$MODULE_SIG_PROTECT_INT" \
    -o "$RUN_ROOT/artifacts/expose-init" \
    "$EXPOSE_ROOT/tools/noncredit-boot-assembler/noncredit_init.c"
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
     "$RUN_ROOT/artifacts/expose-init" \
     "$RUN_ROOT/artifacts/expose-init-runtime" \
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
    "$RUN_ROOT"/d3-modules/*.ko \
    >"$RUN_ROOT/leaf-artifacts.sha256"
```

## Fixed touch-delta module identities

The three separately staged touch-delta bytes must match these rows. Modules
already supplied by the reviewed D3 closure are hash-bound by that plan rather
than copied into `/expose-extra-modules` a second time.

| Module | Bytes | SHA-256 |
| --- | ---: | --- |
| `touchpanel_event_notify.ko` | 12,608 | `ac515744a3034c3798dc3afede00b98d04cc73caedfa419a1534cfff04e116fe` |
| `spi-msm-geni.ko` | 119,192 | `d72822dd8102cad2b9a0a98e9d8e4154898835f7e27a5d24332fa4178b4ce0fd` |
| `ft3683g.ko` | 502,384 | `182cda93a804fa774818de776f602c9105641cdc71c134b82a4fac201b60f600` |

Fail the build unless the staged files match the table:

```sh
test "$(stat -c '%s' "$RUN_ROOT/modules/touchpanel_event_notify.ko")" = 12608
test "$(sha256sum "$RUN_ROOT/modules/touchpanel_event_notify.ko" | awk '{print $1}')" = ac515744a3034c3798dc3afede00b98d04cc73caedfa419a1534cfff04e116fe
test "$(stat -c '%s' "$RUN_ROOT/modules/spi-msm-geni.ko")" = 119192
test "$(sha256sum "$RUN_ROOT/modules/spi-msm-geni.ko" | awk '{print $1}')" = d72822dd8102cad2b9a0a98e9d8e4154898835f7e27a5d24332fa4178b4ce0fd
test "$(stat -c '%s' "$RUN_ROOT/modules/ft3683g.ko")" = 502384
test "$(sha256sum "$RUN_ROOT/modules/ft3683g.ko" | awk '{print $1}')" = 182cda93a804fa774818de776f602c9105641cdc71c134b82a4fac201b60f600
```

## Final-image assembly boundary

The final artifact is one no-handoff, bootloader-returning image whose
initramfs has the runtime paths above, the D3 display module closure, CDC ACM
evidence, and `STAGE0_CONTROL_SECONDS >= 420`. This ceiling covers the three
serialized hard readiness waits, both 45-second frame holds, the 90-second
attended-input window, the live DRM probe, and postmortem collection. The inner
runner uses a parent-death signal, so an outer timeout also kills its DRM/Exact
child rather than orphaning it. The artifact name and filename both contain
`noncredit-diagnostic`; the image, cmdline, and evidence all positively state
that item-12 qualification and pixel credit are false.

These are the remaining build-machine commands. They build only; they do not
use ssh, adb, fastboot, or any attached device.

### Diagnostic-only gate-less variant

The ordinary instructions below remain the default. To isolate
`noncredit_init`, and only for that experiment, invoke the unattended runner
with the full case-sensitive option:

```sh
tools/run-nothing-rung1-unattended-build.sh \
  --DANGEROUSLY-BUILD-GATELESS-NONCREDIT-INIT-DIAGNOSTIC-ONLY
```

This is not a cmdline bypass. The generated manifest maps the already-built
ordinary `expose-init-runtime` leaf to `/expose-init`, omits
`/expose-init-runtime`, and the special assembler validator rejects any other
shape. The artifact marker name contains
`gateless-noncredit-init-diagnostic-only`; the filename ends in
`.GATELESS-NONCREDIT-INIT-DIAGNOSTIC-ONLY.boot.img`; and its separate evidence
records `noncredit_init_interposed=false`. Item-12 qualification,
DeveloperPixelProof, and LLP 0151 credit remain false. It uses the separate
exact comparison policy
`acm-163-gateless-noncredit-init-diagnostic-only-comparison-policy.json`; the
ordinary comparison policy is unchanged.

```sh
export ASSEMBLER="$EXPOSE_ROOT/tools/noncredit-boot-assembler/noncredit_boot_assembler.py"
export BUILDER_SCRIPT="$EXPOSE_ROOT/scripts/build-nothing-phone-source-kernel-boot-probe.sh"
export KERNEL_COMMIT=3637f4904cf55eb3e7eccb9d747d754a4e199740
export KERNEL_ARCHIVE_SHA256="$(python3 "$ASSEMBLER" hash-git-archive "$KERNEL_BASE_DIR" "$KERNEL_COMMIT")"
export MAKE_JOBS=<reviewed-positive-integer>
export CLANG_BINARY="$CLANG_DIR/bin/clang"
export DECLARED_MANIFEST="$RUN_ROOT/noncredit-declared-inputs.json"
export INPUT_PLAN="$RUN_ROOT/initramfs-inputs.tsv"
export OUTPUT_DIR="$RUN_ROOT/noncredit-image-output"
export CANDIDATE_IMAGE="$OUTPUT_DIR/n-silver-rung1-exact-touch-v1-noncredit-diagnostic.noncredit-diagnostic.boot.img"
test -f "$GOLDEN_IMAGE"
test "$(sha256sum "$GOLDEN_IMAGE" | awk '{print $1}')" = \
    0331cc6c5fd7f63917131ab1ea5e77405152ecbb569cd15295b2b947f88477ee
test -f "$D3_AUX_INPUTS"
test -f "$CLANG_BINARY"
test ! -e "$DECLARED_MANIFEST"
test ! -e "$INPUT_PLAN"
test ! -e "$OUTPUT_DIR"
```

Generate the declared-input manifest. This helper records every final source
file by absolute path, SHA-256, size, destination, and mode, and records the
three source-free boot mount directories explicitly by kind, destination,
mode, uid, and gid. It refuses duplicate destinations and refuses
vendor/module inputs located in the tracked Expose tree.

```sh
python3 - "$DECLARED_MANIFEST" "$INPUT_PLAN" <<'PY'
import hashlib
import json
import os
import sys
from pathlib import Path

manifest_path = Path(os.sys.argv[1])
plan_path = Path(os.sys.argv[2])
root = Path(os.environ["EXPOSE_ROOT"]).resolve(strict=True)
run = Path(os.environ["RUN_ROOT"]).resolve(strict=True)
sys.path.insert(0, str(root / "tools"))
from expose_module_load_list import parse_module_load_list

def plain(path_text):
    path = Path(path_text)
    if not path.is_absolute() or path != path.resolve(strict=True):
        raise SystemExit(f"not a canonical absolute input: {path}")
    status = path.lstat()
    if path.is_symlink() or not path.is_file():
        raise SystemExit(f"not a plain input file: {path}")
    data = path.read_bytes()
    if len(data) != status.st_size:
        raise SystemExit(f"input changed while reading: {path}")
    return path, data

def row(source, destination, mode):
    path, data = plain(source)
    if destination.endswith(".ko") or destination.startswith("/lib/firmware/"):
        try:
            path.relative_to(root)
        except ValueError:
            pass
        else:
            raise SystemExit(f"vendor byte points into tracked tree: {path}")
    return {
        "source": {
            "path": str(path),
            "sha256": hashlib.sha256(data).hexdigest(),
            "size": len(data),
        },
        "destination": destination,
        "mode": mode,
    }

def directory(destination):
    return {
        "kind": "directory", "destination": destination,
        "mode": "0755", "uid": 0, "gid": 0,
    }

rows = [
    directory("/dev"),
    directory("/proc"),
    directory("/sys"),
    row(run / "artifacts/expose-init", "/expose-init", "0755"),
    row(run / "artifacts/expose-init-runtime", "/expose-init-runtime", "0755"),
    row(run / "artifacts/expose-tool", "/expose-tool", "0755"),
    row(run / "artifacts/expose-rc", "/expose-rc", "0644"),
    row(run / "artifacts/expose-drm-probe", "/expose-drm-probe", "0755"),
    row(run / "artifacts/expose-exact-native-host-gate", "/expose-exact-native-host-gate", "0755"),
    row(run / "artifacts/expose-modules.load", "/expose-modules.load", "0444"),
    row(run / "artifacts/expose-focaltech-touch-modules.load", "/expose-focaltech-touch-modules.load", "0444"),
    row(run / "modules/expose_sgm_force_regulators.ko", "/expose-extra-modules/expose_sgm_force_regulators.ko", "0444"),
]
for name in (
    "touchpanel_event_notify.ko", "spi-msm-geni.ko", "ft3683g.ko",
):
    rows.append(row(run / "modules" / name, "/expose-extra-modules/" + name, "0444"))

load_entries = parse_module_load_list(run / "artifacts/expose-modules.load")
for entry in load_entries:
    rows.append(
        row(run / "d3-modules" / entry.filename,
            "/lib/modules/" + entry.filename, "0444")
    )

aux_path = Path(os.environ["D3_AUX_INPUTS"])
for line_number, line in enumerate(aux_path.read_text(encoding="utf-8").splitlines(), 1):
    if not line:
        raise SystemExit(f"blank D3 auxiliary row at line {line_number}")
    fields = line.split("\t")
    if len(fields) != 3:
        raise SystemExit(f"D3 auxiliary line {line_number} does not have three TSV fields")
    rows.append(row(*fields))

destinations = [entry["destination"] for entry in rows]
if len(destinations) != len(set(destinations)):
    raise SystemExit("duplicate initramfs destination in generated input plan")
with plan_path.open("x", encoding="utf-8") as output:
    for entry in sorted(rows, key=lambda value: value["destination"]):
        if entry.get("kind") == "directory":
            output.write(
                f'directory\t{entry["destination"]}\t{entry["mode"]}\t'
                f'{entry["uid"]}\t{entry["gid"]}\n'
            )
        else:
            output.write(
                f'file\t{entry["source"]["path"]}\t{entry["destination"]}\t'
                f'{entry["mode"]}\t{entry["source"]["size"]}\t'
                f'{entry["source"]["sha256"]}\n'
            )

def pin(name):
    path, data = plain(os.environ[name])
    return {"path": str(path), "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}

sig_protect = os.environ["MODULE_SIG_PROTECT"]
if sig_protect not in ("true", "false"):
    raise SystemExit("MODULE_SIG_PROTECT must be true or false")
manifest = {
    "schema_version": 1,
    "artifact": {
        "name": "n-silver-rung1-exact-touch-v1-noncredit-diagnostic",
        "probe_tag": "n-silver-rung1-exact-touch-v1-noncredit",
    },
    "claims": {
        "image_class": "noncredit-diagnostic",
        "llp_0137_item_12_qualified": False,
        "llp_0147_developer_pixel_proof": False,
        "llp_0151_credit": False,
    },
    "build_identities": {
        "module_archive_build": "2603231635",
        "installed_build": "2601281407",
        "relation": "mismatch-acknowledged",
    },
    "kernel": {
        "source_dir": str(Path(os.environ["KERNEL_BASE_DIR"]).resolve(strict=True)),
        "commit": os.environ["KERNEL_COMMIT"],
        "archive_sha256": os.environ["KERNEL_ARCHIVE_SHA256"],
        "config": pin("KERNEL_CONFIG"),
        "abi_symbollist": pin("ABI_SYMLIST"),
        "clang_dir": str(Path(os.environ["CLANG_DIR"]).resolve(strict=True)),
        "clang": pin("CLANG_BINARY"),
        "system_trusted_keys": pin("SYSTEM_TRUSTED_KEYS"),
        "build_user": "kleaf",
        "build_host": "expose-rung1-noncredit",
        "build_timestamp": os.environ["KBUILD_BUILD_TIMESTAMP"],
        "module_sig_protect": sig_protect == "true",
    },
    "stock_boot": pin("STOCK_BOOT"),
    "builder": {
        "driver": "nothing-source-kernel-v1",
        "script": pin("BUILDER_SCRIPT"),
        "expose_build_root": str(Path(os.environ["NONCREDIT_BUILD_ROOT"]).resolve(strict=True)),
        "make_jobs": int(os.environ["MAKE_JOBS"]),
    },
    "initramfs": {"entries": sorted(rows, key=lambda value: value["destination"])},
    "boot": {
        "header_version": 4,
        "ramdisk_size": 0,
        "cmdline": [
            "rdinit=/expose-init", "init=/expose-init",
            "expose.probe=n-silver-rung1-exact-touch-v1-noncredit", "panic=30",
            "ramoops.mem_address=0xaffbff000", "ramoops.mem_size=0x400000",
            "ramoops.record_size=0", "ramoops.console_size=0x200000",
            "ramoops.pmsg_size=0x200000", "ramoops.ftrace_size=0",
            "ramoops.mem_type=2",
        ],
    },
    "module_loading": {
        "force_load": False,
        "list_path": "/expose-modules.load",
        "module_root": "/lib/modules",
        "ordered_count": len(load_entries),
    },
}
with manifest_path.open("x", encoding="utf-8") as output:
    json.dump(manifest, output, sort_keys=True, indent=2)
    output.write("\n")
PY
```

Validate, assemble, inspect, and compare. `assemble` creates a fresh output
directory and performs a full kernel rebuild; it does not repack `acm-163`.

```sh
python3 "$ASSEMBLER" validate --manifest "$DECLARED_MANIFEST"
python3 "$ASSEMBLER" assemble \
    --manifest "$DECLARED_MANIFEST" \
    --output-dir "$OUTPUT_DIR"
test -f "$CANDIDATE_IMAGE"
sha256sum "$CANDIDATE_IMAGE" >"$RUN_ROOT/candidate-image.sha256"
python3 "$ASSEMBLER" inspect \
    --image "$GOLDEN_IMAGE" \
    --output "$RUN_ROOT/acm-163-structural.json"
python3 "$ASSEMBLER" inspect \
    --image "$CANDIDATE_IMAGE" \
    --output "$RUN_ROOT/candidate-structural-readback.json"
python3 "$ASSEMBLER" compare \
    --golden "$GOLDEN_IMAGE" \
    --candidate "$CANDIDATE_IMAGE" \
    --policy "$EXPOSE_ROOT/tools/noncredit-boot-assembler/acm-163-comparison-policy.json" \
    --output "$RUN_ROOT/acm-163-structural-comparison.json"
```

The first real comparison may exit `1`: that means the supplied golden has a
difference the checked-in policy did not explain, or a checked-in expectation
was stale. Preserve the JSON and bring it back. Do not edit the policy on the
build machine merely to make the command pass. The candidate is not eligible
for the attended run until the exact report has no unexplained differences and
no unused explanations.

<!-- @ref LLP 0118#35-artifact-provenance-rules — Vendor module bytes remain external build inputs and never enter tracked paths. -->
<!-- @ref LLP 0157#1-tappable-counter-with-haptic-feedback — The build binds real evdev input while preserving the D3 display path. -->
