# 20260504T013951Z N-PINK Volatile Keyboard Shell Run Capsule

Lane: `N-PINK`
Attention: attended
Status: ready / waiting for operator
Classification: installed `boot_a` visible-keyboard convergence run; no metadata write

## Purpose

Run the staged volatile Pink keyboard shell image as the next N-PINK phone step.
This is the fastest safe proof still missing before the metadata-rootfs gate:
the same installed `boot_a` route must show Expose text on the built-in panel
and accept physical USB keyboard shell commands.

This capsule does not authorize a D6 claim. A positive result advances N-PINK
from photo-proven display text to visible keyboard-shell input. It still will
not prove persistent rootfs readback, reboot/power-cycle persistence, or
non-operator reproduction.

## Artifact

```text
label=bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-003
boot_img_sha256=5ac7c539ab1c1bb5f147db00531d20a5a6430a1adf89f18d53e4f61ceccd1de8
windows_path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-003\boot.img
build_note=docs/d6-fleet/runs/20260504T040318Z-n-pink-current-keyboard-shell-volatile-sgm-003-build.md
phone_payload_writes=volatile /tmp/expose-control only; no /metadata mount
stock_boot_a_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
```

## Required Claims

Before touching the phone, reread the board and claim:

```text
operator
windows-bench-usb
sacrificial-installed-boot
powered-hub-keyboard
```

Do not claim `metadata-destructive-write`; this image must not write metadata.

## Preflight

1. Confirm Pink is the physical device on the Windows bench and serial-pin every
   tool invocation to `003163628001520`.
2. Stop or prove absent any stale Pink polling loop on the Windows bench before
   flashing. The prior stale pattern was repeated `fastboot devices` / `adb -s
   003163628001520 get-state` polling from an old local shell. The known stale
   local poller `96835` was stopped in
   `docs/d6-fleet/runs/20260504T014710Z-n-pink-stale-poller-cleanup.md`, but
   this preflight still needs a fresh check before the attended run.
3. Put N-PINK on the powered hub with the physical USB keyboard attached from
   the start of the run.
4. Start camera/video capture before the flash. The camera must see the built-in
   screen and the typed keyboard sequence.
5. Verify the staged probe image hash on Windows before running the drill.

## Windows Drill

Run from the Windows bench:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-current-keyboard-shell-volatile-sgm-003 `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-003\boot.img `
  -ExpectedProbeSha256 5ac7c539ab1c1bb5f147db00531d20a5a6430a1adf89f18d53e4f61ceccd1de8 `
  -ExpectedProbeResult Fastboot `
  -FastbootWaitSeconds 300 `
  -AdbWaitSeconds 240
```

The expected positive banner for this `-sgm-003` image is the later
`EXPOSE D6 SHELL` screen, not the older `EXPOSE D3 DRM` KMS smoke banner. The
payload runs a short SGM/brightness primer before the shell; if a primer or any
other earlier screen shows only `EXPOSE D3 DRM`, capture it as display
evidence, stop treating that attempt as this capsule's positive path, and
preserve the Windows drill artifacts for review.

When the built-in screen shows the D6 Expose shell, type these exact commands on
the physical keyboard:

```text
STATUS
MARK PINKD6
READMARK
DONE
```

## Proof

Positive proof requires all of:

- Camera evidence of the built-in panel showing `EXPOSE D6 SHELL`.
- Typed `STATUS`, `MARK PINKD6`, `READMARK`, and `DONE` visible on-screen.
- `MARK PINKD6` and `READMARK` visibly succeed before `DONE`.
- The wrapper observes the expected fastboot return.
- Stock `boot_a` restore returns Android on serial `003163628001520`.
- Local Windows evidence review passes with `probe_fastboot_ok=True` and
  `restore_boot_ok=True`.

## Disproof

Treat any of these as a negative or blocked result:

- No built-in Expose shell text.
- The older `EXPOSE D3 DRM` banner appears instead of `EXPOSE D6 SHELL`.
- Built-in text appears but physical keyboard input is absent.
- Wrong serial or more than one Windows fastboot/ADB target.
- Probe image hash mismatch.
- Restore does not return stock Android.
- The run needs recovery beyond stock `boot_a` restore.

## Post-Run Evidence

After the drill and stock restore:

1. Export the Windows evidence zip with the existing Pink export script.
2. Review the zip locally with `scripts/review-nothing-phone-pink-windows-bench.sh`.
3. Record the drill directory, zip path, zip SHA-256, review directory, review
   `status`, `gap_count`, `probe_fastboot_ok`, and `restore_boot_ok` in a new
   result note.
4. Update `docs/d6-fleet/lanes/n-pink.md`, the board, and the operator action
   log whether the run passes, fails, or blocks.
5. If keyboard input passes, prepare a claimed-run manifest for
   `scripts/audit-n-pink-d6-completion.sh` that marks only the genuinely proven
   gates as `yes`. Do not mark rootfs/persistence gates yes from this volatile
   run.

## Next Gate

Only after this run proves visible keyboard shell input should N-PINK move to
the blocked metadata-rootfs shell candidate in
`docs/d6-fleet/runs/20260504T012325Z-n-pink-d6-metadata-rootfs-shell-build-001.md`.
That later run still requires target sign-off, `metadata-destructive-write`,
a pre-write metadata snapshot, and a fresh destructive-write capsule.

For the full post-run branch table, use
`docs/d6-fleet/runs/20260504T022900Z-n-pink-volatile-keyboard-outcome-branches.md`.
