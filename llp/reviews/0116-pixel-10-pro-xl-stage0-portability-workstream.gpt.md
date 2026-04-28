# Review of LLP 0116: Pixel 10 Pro XL Stage0 Portability Workstream

**Reviewer:** GPT-5 Codex
**Date:** 2026-04-28

## Overall Assessment

The plan has the right strategic shape: use Pixel as a bounded portability
workstream, keep Nothing primary, and test whether the new source-kernel
built-in-initramfs stage0 lane generalizes beyond Qualcomm/Nothing.

The main problem is sequencing and acceptance criteria. The draft borrows the
Nothing M7 outcome, but it does not carry over several hard-won constraints from
that work: no-handoff probes are poor evidence unless a durable evidence channel
is already proven, control-plane/payload modes depend on storage bring-up, and
the Nothing builder is a make/.config pipeline while the Pixel kernel path is
expected to be Bazel/Kleaf.

## Findings

### 1. P1 starts with a no-handoff dwell, but the success criterion requires evidence that this path usually cannot produce

P1 asks the first phone-side Pixel test to run `NATIVE_INIT_STAGE0_DWELL=1`,
wait for the dwell to elapse, and then treat clean stock return as proving
stage0 portability at the dwell level. That mode exits by sysrq crash / reboot
fallback instead of handing off to stock init. On Nothing, the comparable
no-handoff dwell returned to stock but did not retain native PID 1 lines; the
interpretation explicitly said not to treat it as proof that all stage0
inventory ran.

This matters more on Pixel because LLP 0105 requires a recoverable evidence path
before more aggressive probes. Without proven Pixel pstore/ramoops/serial
evidence for this exact source-kernel lane, P1 can produce the most ambiguous
possible result: the phone returns to stock, but the bundle does not prove
whether `/expose-init` ran, how far it got, or why it exited.

Recommendation: make the first Pixel phone probe a minimal native handoff or a
short dwell-then-handoff image so same-boot Android logcat can capture
`EXPOSE-BUILTIN-NATIVE-INIT` markers. Reserve no-handoff dwell for a later step
with a pre-declared durable evidence channel.

### 2. P2 lists control-plane and payload probes while excluding the storage/module work they currently require

P2 includes control-plane and payload modes, but the current source and builder
make those modes dependent on the storage-probe path:

- `EXPOSE_ENABLE_STAGE0_CONTROL_PLANE` requires
  `EXPOSE_ENABLE_STAGE0_STORAGE_PROBE`
- `EXPOSE_ENABLE_STAGE0_PAYLOAD` requires
  `EXPOSE_ENABLE_STAGE0_CONTROL_PLANE`

On Nothing, the storage path only became meaningful after explicit `/dev`
creation plus vendor module loading brought `/dev/block/by-name` online. LLP
0116 then says P2 excludes any mode involving vendor module loading from the
Pixel ramdisk. That combination makes the Pixel control-plane/payload steps
underspecified: they may silently skip, fail for lack of by-name devices, or be
misread as stage0 portability failures when the real missing piece is Tensor
storage-driver bring-up.

Recommendation: split P2 into a basic lifecycle-parity tier and a separate
Tensor storage/module tier. Make control-plane and payload conditional on first
proving `/dev/block/by-name` appears without module loading, or explicitly scope
the Tensor module-load abstraction as its own milestone.

### 3. M2 says to copy the Nothing builder, but the build systems do not appear isomorphic

M1 correctly expects the Pixel kernel source path to use the upstream Tensor
Bazel/Kleaf flow. M2 then says to copy the Nothing built-in-initramfs builder
and replace inputs. The Nothing source-kernel builder assumes a raw kernel tree,
a seed `.config`, `scripts/config`, direct `make olddefconfig`, direct `make`,
and a final `arch/arm64/boot/Image` replacement into a stock `boot.img`.

That may not translate cleanly to Tensor/Kleaf. The plan needs an explicit build
system adaptation step: how to inject `CONFIG_INITRAMFS_SOURCE` through the
Pixel build rule, how to preserve any vendor/GKI ABI expectations, which kernel
artifact is actually accepted by the Pixel `boot.img`, and how the Pixel AVB
footer/header recipe composes with the source-built kernel output.

Recommendation: change M2 from "copy the Nothing builder" to "reuse its
artifact/manifest contract, but implement a Pixel/Kleaf adapter." Treat a
successful CONFIG_INITRAMFS_SOURCE injection through the Tensor build as a named
acceptance point before producing the final `boot.img`.

### 4. The refactor pass is scheduled too early

M3 says to refactor after M2 produces a working build. At that point, the Pixel
artifact may only be a build artifact; it may not have reached `/expose-init` on
hardware. Refactoring the shared stage0 tree before P1/P2 proves the Pixel path
is real risks changing the Nothing-critical code around an unvalidated port.

Recommendation: defer M3 until after the first Pixel handoff probe proves that
the source-kernel built-in-initramfs lane runs native `/expose-init` and returns
under the source kernel. If P1 fails before that point, record a portability
finding without refactoring.

## Suggestions

- Update `scripts/collect-pixel-10-pro-xl-probe-evidence.sh` or the P1/P2 runner
  contract so built-in-initramfs markers are first-class. The current filtered
  pattern is still centered on `EXPOSE-INITBOOT` / BusyBox style probes, while
  the new lane should surface `EXPOSE-BUILTIN-NATIVE-INIT`, source-kernel
  `/proc/version`, and `/expose-init` details directly.
- Add an explicit "ordinary boot.img ramdisk is not this path" note to the
  summary or M2. LLP 0108 already warns that Pixel `boot.img` ramdisk swaps did
  not prove early-userspace control; LLP 0116 should state that it is testing the
  separate kernel built-in initramfs mechanism.
- Add a stop condition for source-kernel Android handoff failures caused by
  module signature, KMI, or vendor-module incompatibility. Those are Pixel kernel
  integration failures, not necessarily `expose-init` portability failures.
