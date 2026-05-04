# 20260504T014219Z N-PINK Metadata Rootfs Destructive Capsule

Lane: `N-PINK`
Attention: attended or explicitly recovery-safe semi-attended
Status: blocked
Classification: first Nothing metadata-rootfs write candidate; destructive

## Purpose

Prepare the later N-PINK metadata-rootfs shell run so it is ready once the
volatile keyboard shell proves visible physical input and the metadata target
is signed off.

This capsule must not be run now. It writes `/expose-metadata/d6` on the
Nothing `metadata` partition. It is either the fleet's first destructive
rootfs write or depends on a prior clean destructive-write recovery being
recorded in `docs/d6-fleet/decisions.md`.

## Blockers

- The volatile keyboard shell run in
  `docs/d6-fleet/runs/20260504T013951Z-n-pink-volatile-keyboard-shell-run-capsule.md`
  has not yet proven physical USB keyboard shell input on Pink.
- `docs/nothing-rootfs-target-decision.md` still lacks Charlie's sign-off.
- `docs/d6-fleet/decisions.md` records no clean first destructive-write
  recovery, so `metadata-destructive-write` remains the required global
  destructive-write resource.
- The image is intentionally not staged to Windows yet.

## Artifact

```text
label=bootimg-d6-pink-current-rm69260-metadata-rootfs-shell-001
boot_img_sha256=49a95459759487d551f9a657d0edc8804ac323f436700f83862e1b92165a4c61
builder_boot_img=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-metadata-rootfs-shell-001/boot.img
future_windows_path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-metadata-rootfs-shell-001\boot.img
build_note=docs/d6-fleet/runs/20260504T012325Z-n-pink-d6-metadata-rootfs-shell-build-001.md
rootfs_bundle=/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T012450Z-n-pink-d6-metadata-rootfs-001
rootfs_bundle_review=PASS pass_count=37 gap_count=0
currentness_audit=docs/d6-fleet/runs/20260504T031111Z-n-pink-metadata-rootfs-currentness-audit.md
target_partition=/dev/block/by-name/metadata
target_mount=/expose-metadata
target_dir=/expose-metadata/d6
android_post_restore_path=/metadata/d6
stock_boot_a_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
```

## Required Claims

Before staging or running this image, reread the board and claim:

```text
metadata-destructive-write
operator
windows-bench-usb
sacrificial-installed-boot
powered-hub-keyboard
```

If `docs/d6-fleet/decisions.md` later records a clean first destructive-write
recovery, the board may replace `metadata-destructive-write` with the current
Nothing-family destructive resource. Until then, use `metadata-destructive-write`.

## Pre-Write Snapshot

Capture a fresh Pink-specific pre-write baseline. Do not reuse the Clear
pre-write bundle as the Pink baseline.

Suggested Windows commands:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\capture-nothing-phone-pink-windows-bench-state.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-d6-metadata-rootfs-prewrite `
  -CaptureLogcat `
  -FailOnReadinessGap

C:\Users\cchee\Android\platform-tools\adb.exe -s 003163628001520 reboot bootloader
C:\Users\cchee\Android\platform-tools\fastboot.exe -s 003163628001520 getvar all *> C:\Users\cchee\projects\expose\roms-etc\nothing-pink-windows-bench-state\n-pink-d6-metadata-prewrite-fastboot-getvar-all.txt
C:\Users\cchee\Android\platform-tools\fastboot.exe -s 003163628001520 getvar partition-size:metadata *> C:\Users\cchee\projects\expose\roms-etc\nothing-pink-windows-bench-state\n-pink-d6-metadata-prewrite-partition-size-metadata.txt
C:\Users\cchee\Android\platform-tools\fastboot.exe -s 003163628001520 reboot
```

The pre-write result must record serial `003163628001520`, slot `_a`, stock
Android fingerprint, stock `boot_a` hash, bootloader `unlocked=yes`, and
`partition-size:metadata`.

## Staging

Only after all blockers clear, copy the builder image into the Windows probe
inbox and verify its SHA-256 on Windows:

```powershell
New-Item -ItemType Directory -Force -Path C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-metadata-rootfs-shell-001 | Out-Null
Get-FileHash -Algorithm SHA256 C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-metadata-rootfs-shell-001\boot.img
```

The expected hash is
`49a95459759487d551f9a657d0edc8804ac323f436700f83862e1b92165a4c61`.

## Windows Drill

Run from the Windows bench after the pre-write snapshot and staging check:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-current-metadata-rootfs-shell-001 `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-metadata-rootfs-shell-001\boot.img `
  -ExpectedProbeSha256 49a95459759487d551f9a657d0edc8804ac323f436700f83862e1b92165a4c61 `
  -ExpectedProbeResult Fastboot `
  -TargetMarkerPath /metadata/d6/marker.txt `
  -FastbootWaitSeconds 420 `
  -AdbWaitSeconds 240
```

When the built-in screen shows `EXPOSE D6 SHELL`, type:

```text
STATUS
MARK PINKD6
READMARK
DONE
```

## Proof

Positive proof for the destructive S1/rootfs step requires:

- Camera evidence of `EXPOSE D6 SHELL` and the typed command sequence.
- `MARK PINKD6` and `READMARK` visibly succeed on-screen.
- The payload copies `busybox` and `init` into `/expose-metadata/d6`.
- The payload writes shell transcript, marker, phase, kmsg, and rootfs-list
  files under `/expose-metadata/d6`.
- The wrapper observes the expected fastboot return and restores stock `boot_a`.
- Post-restore stock Android can read enough `/metadata/d6` evidence to confirm
  the write, or a later Expose boot reads it back.

This still does not complete D6 unless the same N-PINK route also proves reboot
and physical power-cycle persistence plus non-operator reproduction.

## Recovery

Primary rollback if metadata breaks Android boot or setup:

```powershell
C:\Users\cchee\Android\platform-tools\fastboot.exe -s 003163628001520 erase metadata
C:\Users\cchee\Android\platform-tools\fastboot.exe -s 003163628001520 flash boot_a C:\Users\cchee\projects\expose\roms-etc\NothingPhoneUnbrickFiles\ReadBackFiles-pink-20260428-0024-fresh-bootchain-readback\ReadBack_COM3_0x43cb8c00_boot_a_boot.img
C:\Users\cchee\Android\platform-tools\fastboot.exe -s 003163628001520 reboot
```

Fallback recovery remains LLP 0113 Windows service tooling with `Flash Userdata`
unchecked unless a wipe is explicitly accepted.

## Post-Run Evidence

After stock Android returns:

1. Export the Windows evidence zip.
2. Review it locally with `scripts/review-nothing-phone-pink-windows-bench.sh`.
3. Capture any readable `/metadata/d6` files with the read-only collector:

   ```sh
   EXPOSE_BUILD_ROOT=/Users/ccheever/expose-build \
     scripts/collect-nothing-d6-metadata-rootfs-evidence.sh \
       --serial 003163628001520 \
       --label n-pink-current-metadata-rootfs-shell-001 \
       --adb /path/to/adb
   ```

4. Write a result note with the drill directory, exported zip, SHA-256s, review
   result, and whether rootfs readback was proven.
5. Run `scripts/audit-n-pink-d6-completion.sh` with a claimed-run manifest that
   marks only the genuinely proven D6 gates as `yes`.
6. If metadata recovery is clean and this is the fleet's first destructive
   write, update `docs/d6-fleet/decisions.md` before any second destructive
   write is scheduled.
