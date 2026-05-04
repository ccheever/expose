# 20260504T113357Z N-PINK Metadata Rootfs Brightness 011 Destructive Capsule

Lane: `N-PINK`
Attention: attended or explicitly recovery-safe semi-attended
Status: blocked
Classification: first Nothing metadata-rootfs write candidate; destructive

## Purpose

Prepare the later N-PINK metadata-rootfs shell run for candidate `011` so the
lane has an explicit destructive path after a volatile Pink shell proves
visible physical keyboard input.

This capsule must not be run now. It writes `/expose-metadata/d6` on the
Nothing `metadata` partition. It is either the fleet's first destructive
rootfs write or depends on a prior clean destructive-write recovery being
recorded in `docs/d6-fleet/decisions.md`.

## Blockers

- Volatile candidate `010` has not yet proven visible `EXPOSE D6 SHELL` plus
  physical USB keyboard input on Pink.
- The operator is unavailable, so screen observation, keyboard typing, hub
  movement, and manual recovery are blocked.
- `docs/d6-fleet/decisions.md` records no clean first destructive-write
  recovery, so `metadata-destructive-write` remains the required global
  destructive-write resource.
- The Pink pre-write metadata snapshot has not been captured for this
  candidate.
- The image is intentionally not staged to Windows yet.

## Artifact

```text
artifact_label=bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-011
windows_label=n-pink-current-keyboard-shell-sgm-metadata-rootfs-brightness-011
boot_img_sha256=ba15ce3dd3ecce45663b8942a98f8f6b5e435f4d7f920758fbb24a807f03dbc1
builder_boot_img=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-011/boot.img
local_boot_img=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-011/boot.img
future_windows_path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-011\boot.img
build_note=docs/d6-fleet/runs/20260504T112339Z-n-pink-sgm-metadata-rootfs-brightness-011-build-stage.md
rootfs_bundle=/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T012450Z-n-pink-d6-metadata-rootfs-001
d6_rootfs_manifest_sha256=87ab4c9537a97978086cd0c9c5ed6221ef586657e143d362e801d19afabfde58
payload_tool_sha256=631b3fa4c7df32f2d66992480b2073a7229bc370345a198f17270d1b59b8bb60
payload_rc_sha256=896159a27c7418546eab5683a416423af6e269f1c9aded84a634ff940a3033a1
target_partition=/dev/block/by-name/metadata
target_mount=/expose-metadata
target_dir=/expose-metadata/d6
android_post_restore_path=/metadata/d6
stock_boot_a_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
```

The embedded rootfs manifest matches the previously reviewed Pink rootfs
bundle used by `008`; the local rootfs reviewer was not rerun for `011`
because the local bundle directory was absent during the build-stage pass.

## Required Claims

Before staging or running this image, reread the board and claim:

```text
metadata-destructive-write
nothing-destructive-write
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
pre-write bundle or an older Pink status capture as the Pink `011` baseline.

Suggested Windows commands:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\capture-nothing-phone-pink-windows-bench-state.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-d6-metadata-rootfs-brightness-011-prewrite `
  -CaptureLogcat `
  -FailOnReadinessGap

C:\Users\cchee\Android\platform-tools\adb.exe -s 003163628001520 reboot bootloader
C:\Users\cchee\Android\platform-tools\fastboot.exe -s 003163628001520 getvar all *> C:\Users\cchee\projects\expose\roms-etc\nothing-pink-windows-bench-state\n-pink-d6-metadata-brightness-011-prewrite-fastboot-getvar-all.txt
C:\Users\cchee\Android\platform-tools\fastboot.exe -s 003163628001520 getvar partition-size:metadata *> C:\Users\cchee\projects\expose\roms-etc\nothing-pink-windows-bench-state\n-pink-d6-metadata-brightness-011-prewrite-partition-size-metadata.txt
C:\Users\cchee\Android\platform-tools\fastboot.exe -s 003163628001520 reboot
```

The pre-write result must record serial `003163628001520`, slot `_a`, stock
Android fingerprint, stock `boot_a` hash, bootloader `unlocked=yes`, and
`partition-size:metadata`.

## Staging

Only after all blockers clear, copy the builder image into the Windows probe
inbox and verify its SHA-256 on Windows:

```powershell
New-Item -ItemType Directory -Force -Path C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-011 | Out-Null
Get-FileHash -Algorithm SHA256 C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-011\boot.img
```

The expected hash is
`ba15ce3dd3ecce45663b8942a98f8f6b5e435f4d7f920758fbb24a807f03dbc1`.

## Validation

After creating this capsule, the read-only N-PINK status checker was rerun:

```text
bash_n_check=scripts/check-n-pink-lane-status.sh passed
status_file=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status/n-pink-status-20260504T113549Z.txt
metadata_sha256_expected=ba15ce3dd3ecce45663b8942a98f8f6b5e435f4d7f920758fbb24a807f03dbc1
later_destructive_capsule=docs/d6-fleet/runs/20260504T113357Z-n-pink-metadata-rootfs-brightness-011-destructive-capsule.md
windows_volatile_sha256=4a2cecd4472487fa89370c01b7c8f3cd0f8429d70f860c679b4a7791ca0d31c8
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
```

## Windows Drill

Run from the Windows bench only after the pre-write snapshot and staging check:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-current-keyboard-shell-sgm-metadata-rootfs-brightness-011 `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-011\boot.img `
  -ExpectedProbeSha256 ba15ce3dd3ecce45663b8942a98f8f6b5e435f4d7f920758fbb24a807f03dbc1 `
  -ExpectedProbeResult Fastboot `
  -TargetMarkerPath /metadata/d6/marker.txt `
  -FastbootWaitSeconds 600 `
  -AdbWaitSeconds 300
```

When the built-in screen shows `EXPOSE D6 SHELL`, type:

```text
STATUS
MARK PINKD6
READMARK
DONE
```

## Proof

Positive proof for the destructive rootfs step requires:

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
       --label n-pink-current-keyboard-shell-sgm-metadata-rootfs-brightness-011 \
       --adb /path/to/adb
   ```

4. Write a result note with the drill directory, exported zip, SHA-256s,
   review result, and whether rootfs readback was proven.
5. Run `scripts/audit-n-pink-d6-completion.sh` with a claimed-run manifest that
   marks only the genuinely proven D6 gates as `yes`.
6. If metadata recovery is clean and this is the fleet's first destructive
   write, update `docs/d6-fleet/decisions.md` before any second destructive
   write is scheduled.
