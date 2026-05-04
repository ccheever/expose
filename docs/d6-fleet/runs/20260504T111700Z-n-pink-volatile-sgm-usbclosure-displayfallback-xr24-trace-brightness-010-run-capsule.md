# 20260504T111700Z N-PINK Volatile SGM USB Closure Display Fallback XR24 Trace Brightness 010 Run Capsule

Lane: `N-PINK`
Attention: attended
Status: ready / blocked by operator unavailable
Classification: installed `boot_a` visible-keyboard convergence run; no metadata write

## Purpose

Run the staged `010` volatile Pink keyboard shell image as the next N-PINK
phone step after the operator is available again. This is not a repeat of
`-sgm-003`, `sgm-modefix-004`, `006`, `007`, or `009`: it keeps the `009`
volatile SGM USB/XR24 trace path, but adds the Clear `014` D6 shell display
delta that submits the RM69260 connector brightness property (`16383`) in the
initial atomic request before falling back to plane-only or legacy `setplane`.

This capsule does not authorize a D6 claim. A positive result can prove only
visible keyboard-shell input on Pink. It still will not prove persistent rootfs
readback, reboot/power-cycle persistence, or non-operator reproduction.

The payload intentionally runs a brief D3 DRM primer before the shell loop.
Seeing `EXPOSE D3 DRM` briefly is expected; the gate is whether it advances to
`EXPOSE D6 SHELL` and accepts keyboard commands.

## Artifact

```text
windows_label=n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010
artifact_label=bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010
boot_img_sha256=4a2cecd4472487fa89370c01b7c8f3cd0f8429d70f860c679b4a7791ca0d31c8
payload_tool_sha256=631b3fa4c7df32f2d66992480b2073a7229bc370345a198f17270d1b59b8bb60
payload_rc_sha256=81bd6cc83f655864d206fc6403429165d005a1e1d96f3dbcf61cb1afae4e3aa8
windows_path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010\boot.img
build_note=docs/d6-fleet/runs/20260504T111700Z-n-pink-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010-build-stage.md
phone_payload_writes=volatile /tmp/expose-control only; no /metadata mount
stock_boot_a_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
```

## Required Claims

Before touching the phone, reread `docs/d6-fleet/board.md` and claim:

```text
operator
windows-bench-usb
sacrificial-installed-boot
powered-hub-keyboard
```

Create matching filesystem locks under `~/.expose/d6-fleet/locks/` with holder
`Codex N-PINK`, lane `N-PINK`, this capsule as evidence, and a concrete
expiry. Do not claim `metadata-destructive-write` or `nothing-destructive-write`;
this image must not write metadata or any persistent partition other than the
temporary installed `boot_a` flash that the Windows drill restores.

At capsule creation time, the operator was asleep/unavailable, so this run
must wait for a fresh board handoff and fresh filesystem locks.

## Preflight

1. Confirm the operator is present. Do not run this capsule unattended.
2. Confirm Pink is physically on the Windows bench and visible as serial
   `003163628001520`.
3. Confirm no N-CLEAR attended run or recovery process is still active, even if
   a board claim has expired.
4. Confirm the staged Windows image hash:

   ```powershell
   (Get-FileHash -Algorithm SHA256 -Path C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010\boot.img).Hash.ToLowerInvariant()
   ```

5. Confirm no local or Windows stale pollers:

   ```bash
   scripts/check-n-pink-lane-status.sh --check-windows
   ```

   Expected pre-run facts:

   ```text
   windows_volatile_exists=yes
   windows_volatile_sha256=4a2cecd4472487fa89370c01b7c8f3cd0f8429d70f860c679b4a7791ca0d31c8
   local_poller_count=0
   windows_poller_count=0
   ```

6. Keep Pink on the Windows cable until the Windows wrapper has flashed the
   probe and rebooted into it. Then move Pink to the powered keyboard hub only
   when prompted.
7. Start camera/video capture before the flash. The camera must see the built-in
   screen and the typed keyboard sequence.

## Operator Prompt

Use `say` only for the physical handoff:

```bash
say 'N PINK move now. Move Pink from the Windows cable to the powered keyboard hub. Watch the screen. A brief E X P O S E D 3 D R M primer may appear; keep watching. If you see E X P O S E D 6 SHELL, type STATUS enter, MARK PINKD6 enter, READMARK enter, DONE enter. After DONE, move Pink back to the Windows cable.'
```

If the restore window arrives and the operator has not reported a live D6 shell:

```bash
say 'N PINK restore window. If you are not actively typing in the D6 shell, move Pink back from the powered hub to the Windows cable now, and tell me what the screen showed.'
```

## Windows Drill

Preferred local wrapper after claims are in place:

```bash
scripts/run-n-pink-volatile-xr24-trace-brightness-010-attended.sh --execute
```

The wrapper is dry-run by default. In execute mode it verifies the staged hash,
checks for stale pollers, requires the four N-PINK filesystem locks, starts the
Windows drill, waits for `fastboot-reboot-after-probe.txt`, then speaks the
move prompt. The underlying Windows command remains:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010 `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010\boot.img `
  -ExpectedProbeSha256 4a2cecd4472487fa89370c01b7c8f3cd0f8429d70f860c679b4a7791ca0d31c8 `
  -ExpectedProbeResult Fastboot `
  -FastbootWaitSeconds 600 `
  -AdbWaitSeconds 300
```

Do not lower `-FastbootWaitSeconds`: `010` retains the 320 second no-handoff
dwell plus a 13 second payload dispatch delay.

When the built-in screen shows the D6 shell, type these exact commands on the
physical keyboard:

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
- The `EXPOSE D3 DRM` primer appears but the screen never advances to
  `EXPOSE D6 SHELL`.
- Built-in text appears but physical keyboard input is absent.
- Wrong serial or more than one Windows fastboot/ADB target.
- Probe image hash mismatch.
- Restore does not return stock Android.
- The run needs recovery beyond stock `boot_a` restore.

## Post-Run Evidence

After the drill and stock restore:

1. Run or confirm:

   ```bash
   scripts/collect-n-pink-volatile-keyboard-evidence.sh --review
   scripts/intake-n-pink-volatile-keyboard-result.sh --operator-result <result>
   ```

2. Record the drill directory, zip path, zip SHA-256, review directory, review
   `status`, `gap_count`, `probe_fastboot_ok`, and `restore_boot_ok` in a new
   result note.
3. Update `docs/d6-fleet/lanes/n-pink.md`, `docs/d6-fleet/board.md`, and
   `docs/d6-fleet/operator-action-log.md` whether the run passes, fails, or
   blocks.
4. Release N-PINK filesystem locks and board claims after stock state or a
   recovery blocker is documented.
5. If keyboard input passes, prepare a claimed-run manifest for
   `scripts/audit-n-pink-d6-completion.sh` that marks only the genuinely proven
   gates as `yes`. Do not mark rootfs/persistence gates yes from this volatile
   run.

## Next Gate

Only after this run proves visible keyboard shell input should N-PINK promote a
Pink metadata-rootfs candidate. The prepared `011` metadata image still
requires target sign-off, destructive-write claims, a pre-write metadata
snapshot, and a final reread of
`docs/d6-fleet/runs/20260504T113357Z-n-pink-metadata-rootfs-brightness-011-destructive-capsule.md`.
