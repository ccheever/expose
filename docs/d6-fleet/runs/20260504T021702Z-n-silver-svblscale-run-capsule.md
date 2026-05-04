# 20260504T021702Z N-SILVER SV BL Scale Run Capsule

Lane: `N-SILVER`
Attention: attended
Status: superseded by Clear `156` / not a proposed phone run
Classification: one-variable display probe; no boot/rootfs partition write

## Supersession

Do not run this capsule from the current fleet board. Clear `156` ran the
equivalent stock `HWPeripheralDRM::SetBLScale()` / `sv_bl_scale=65535`
one-property side effect on the same RM69260 first-frame 120 tuple and retained
metadata proving the intended atomic write succeeded, but `fps`, `VSYNC`, and
`num_bl_frames` stayed zero. Evidence:
`docs/d6-fleet/runs/20260504T030732Z-n-clear-svblscale-run-156-outcome.md` and
`docs/d6-fleet/runs/20260504T031929Z-n-silver-svblscale-crosslane-closure.md`.

Reopen this capsule only if the fleet board records a Silver-specific reason
why Clear `156` is not equivalent.

## Purpose

This is the historical staged Silver `151` image. The sole display variable is
the stock `HWPeripheralDRM::SetBLScale()` side effect now mapped to connector
`sv_bl_scale=65535`.

This capsule does not authorize unattended phone work. It also does not
authorize `149`, `150`, AIQE blobs, dim-layer clears, plane metadata, sibling
`bl_scale`, QSync/DFPS/tearcheck, generic brightness, panel-status/ESD,
or broad pre/post-kickoff tracing.

## Artifact

```text
label=bootimg-d6-silver-drm-rm69260-mode120-svblscale-acm-151
builder_manifest=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-silver-drm-rm69260-mode120-svblscale-acm-151/manifest.txt
boot_img_sha256=9fa128c2dd3de3759761a49e232c4385b63e683101d7bd8e5f9fe2fee143d4e8
builder_checkout=cdbcb4f3afb247d503974efd970d511df54678cc
repo_dirty=no
artifact_expose_tool_c_sha256=62a34482ff6d6139129f554e08ec3d4417c9f9f6259b60b530d02c73da8876c0
artifact_silver_rc_sha256=e5b294c404e76ac64278d8382663d20a527da07c015e15fbb8ef87c92d33c053
artifact_rc_source=src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-mode120-svblscale-silver-target.rc
```

The source hashes above are from the artifact builder manifest at checkout
`cdbcb4f3afb247d503974efd970d511df54678cc`, not a claim about the current
repository checkout after later documentation and comment corrections.

The image writes diagnostic evidence under
`/expose-metadata/aconfig/expose-silver-d3-svblscale-*`. It must not flash or
persistently modify `boot`, `init_boot`, system partitions, userdata, or a
metadata rootfs.

## Required Claims

Before touching the phone, reread `docs/d6-fleet/board.md`, then claim:

```text
operator
build-machine-usb-silver
build-machine-fastboot
build-machine-adb-server
```

Also create the matching `~/.expose/d6-fleet/locks/` lock files on the host
running the phone commands. Every phone command must be serial-pinned to
`00339362A000940`; unqualified `adb` or `fastboot` is a stop condition.

## Preconditions

1. Confirm the physical device is Nothing Phone (4a) Pro Silver on
   `build-machine`, serial `00339362A000940`.
2. Do only a serial-pinned passive transport inventory before the probe. If
   Silver is absent from both fastboot and ADB, stop and require operator
   recovery; do not start polling loops.
3. Verify the local `boot.img` bytes against
   `9fa128c2dd3de3759761a49e232c4385b63e683101d7bd8e5f9fe2fee143d4e8`.
4. Start camera/video capture before the run. The camera must see the built-in
   panel for the full probe and any fastboot/Android recovery.
5. Reconfirm that the board has explicitly reopened `151` with a
   Silver-specific reason and has not assigned a newer Silver display variable.

## Exact Variable

The target is the known first-frame 120 Hz RM69260 tuple:

```text
connector=62
crtc=164
plane=86
mode=1260x2800
property=sv_bl_scale
value=65535
```

Static evidence behind the variable:

- `HWPeripheralDRM::SetBLScale(unsigned int)` calls DRM op `0x4b` with DPPS
  feature `0xb`.
- DPPS feature `0xb` maps to connector property enum `0x72`.
- Property enum `0x72` maps to `sv_bl_scale`; enum `0x73` maps to sibling
  `bl_scale`.
- Clear `147` closed only manual sibling `bl_scale=1024`, not stock
  `SetBLScale()`.
- DSI connector postkickoff / `failed to dfps update rc=-22` is closed as the
  144-to-120 DFPS branch, not a first-frame 120 blocker.

## Drill

Run only from `build-machine`, after claims and preflight pass. The local image
path must exist and match the hash before the script runs.

```bash
BOOT_IMAGE=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-silver-drm-rm69260-mode120-svblscale-acm-151/boot.img
test "$(sha256sum "$BOOT_IMAGE" | awk '{print $1}')" = "9fa128c2dd3de3759761a49e232c4385b63e683101d7bd8e5f9fe2fee143d4e8"

ANDROID_SERIAL=00339362A000940 \
FASTBOOT_SERIAL=00339362A000940 \
BOOT_IMAGE="$BOOT_IMAGE" \
PROBE_LABEL=d6-silver-drm-rm69260-mode120-svblscale-acm-151 \
ENABLE_LINUX_ACM_MONITOR=1 \
ACM_MONITOR_OPEN_TIMEOUT_SECONDS=75 \
ACM_MONITOR_CAPTURE_SECONDS=150 \
ACM_MONITOR_FIRST_WRITE=status \
ACM_MONITOR_FIRST_WRITE_DELAY_SECONDS=2 \
ACM_MONITOR_FINAL_WRITE=reboot \
ACM_MONITOR_FINAL_WRITE_DELAY_SECONDS=85 \
WAIT_FOR_HANDOFF_SECONDS=45 \
WAIT_FOR_RETURN_SECONDS=300 \
METADATA_ACONFIG_PATTERNS='expose-silver-d3-svblscale-*' \
scripts/run-nothing-phone-boot-probe.sh
```

If the hash check fails, stop. If the script returns with Silver in fastboot,
use only the serial-pinned restore command:

```bash
fastboot -s 00339362A000940 reboot
```

If Silver is not visible to the serial-pinned command, stop with locks/evidence
preserved and require operator recovery.

## Proof

Positive proof requires all of:

- Durable or ACM evidence contains
  `event=payload_drm_atomic_sv_bl_scale_prop id=<nonzero> value=65535`.
- The target atomic path reports success for the first-frame 120 tuple.
- RM engines and Cesta votes remain held through the foreground hold.
- At least one missing display-start signal improves in the same run:
  repeatable visible Expose text, sustained `VSYNC`, nonzero measured FPS or
  frame count, `num_bl_frames>0`, command-DMA frame fields advancing, or
  nonzero actual/panel brightness.
- The phone returns to stock Android or serial-pinned fastboot recovery returns
  it to stock Android.

## Disproof

Treat any of these as negative or blocked:

- `sv_bl_scale` property is missing, property id is zero, or the atomic write
  fails.
- The probe uses any extra display variable beyond `sv_bl_scale=65535`.
- RM/Cesta/DSI/KMS regress before or during the target hold.
- No improvement over the known baseline: `num_bl_frames=0`, VSYNC/FPS are
  zero or absent, command-DMA frame fields remain `0000`, actual brightness is
  zero, and no visible text appears.
- Wrong serial, more than one target, unqualified phone command, image hash
  mismatch, or recovery needs anything beyond the serial-pinned reboot route.

## Post-Run Evidence

After the run and recovery:

1. Record the runner output directory, ACM monitor directory, metadata evidence
   files, boot image hash file, and any camera/video evidence path.
2. Grep the retained kmsg/ACM/metadata evidence for
   `payload_drm_atomic_sv_bl_scale`, `payload_drm_target`, `num_bl_frames`,
   `measured_fps`, `vsync_event`, `retire_frame_event`, `cmd_dma_stats`,
   Cesta status, and actual/panel brightness.
3. Write a result note under `docs/d6-fleet/runs/` whether the run passes,
   fails, or blocks.
4. Update `docs/d6-fleet/lanes/n-silver.md`, the fleet board, and LLP 0120 if
   the result changes the display-blocker interpretation.
