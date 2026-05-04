# 20260504T201252Z N-PINK Static D6 Display Discriminator 012 Run Capsule

Lane: `N-PINK`
Attention: attended
Status: ready; phone not run
Classification: installed `boot_a` static built-in display discriminator; no
metadata write

## Purpose

Run the staged `012` static discriminator to answer one narrow question after
the visual-negative `010` result: can Pink render the D6 shell display surface
itself when USB-host forcing and the keyboard line editor are removed?

This capsule does not authorize a D6 claim. A positive result proves only that
the built-in panel can show a static D6 shell banner on Pink. It does not prove
keyboard input, rootfs write/readback, reboot/power-cycle persistence, or
non-operator reproduction.

## Artifact

```text
windows_label=n-pink-static-d6-display-discriminator-012
artifact_label=bootimg-d6-pink-current-rm69260-static-d6-display-discriminator-012
boot_img_sha256=415983f222fb5c4da75a3266f914d336d2203bfdd2a2060be8ce6c5a9224e5b8
payload_tool_sha256=69049285747633fabcf37b2232e12dc588a0078675a32716c187d80cbc2949ec
payload_rc_sha256=5e54ccb9a579cd0ebb72babbe9e744b54a8b63203e9f0656519a1921e0da4ef7
windows_path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-static-d6-display-discriminator-012\boot.img
build_note=docs/d6-fleet/runs/20260504T201252Z-n-pink-static-d6-display-discriminator-012-build-stage.md
phone_payload_writes=volatile /tmp/expose-control only; no /metadata mount
stock_boot_a_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
```

## Required Claims

Before touching the phone, reread `docs/d6-fleet/board.md` and claim:

```text
operator
windows-bench-usb
sacrificial-installed-boot
```

Create matching filesystem locks under `~/.expose/d6-fleet/locks/` with holder
`Codex N-PINK`, lane `N-PINK`, this capsule as evidence, and a concrete
expiry. Do not claim `powered-hub-keyboard`, `metadata-destructive-write`, or
`nothing-destructive-write`.

## Preflight

1. Confirm the operator is present. Do not run this capsule unattended.
2. Confirm Pink is physically on the Windows bench and visible as serial
   `003163628001520`.
3. Confirm no other lane currently owns `operator` or a conflicting Pink/Windows
   phone resource.
4. Confirm the staged Windows image hash:

   ```powershell
   (Get-FileHash -Algorithm SHA256 -Path C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-static-d6-display-discriminator-012\boot.img).Hash.ToLowerInvariant()
   ```

5. Confirm no local or Windows stale pollers:

   ```bash
   N_PINK_VOLATILE_LABEL=n-pink-static-d6-display-discriminator-012 \
   N_PINK_VOLATILE_SHA256=415983f222fb5c4da75a3266f914d336d2203bfdd2a2060be8ce6c5a9224e5b8 \
   N_PINK_WINDOWS_VOLATILE_PATH='C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-static-d6-display-discriminator-012\boot.img' \
     scripts/check-n-pink-lane-status.sh --check-windows
   ```

   Expected pre-run facts:

   ```text
   windows_volatile_exists=yes
   windows_volatile_sha256=415983f222fb5c4da75a3266f914d336d2203bfdd2a2060be8ce6c5a9224e5b8
   local_poller_count=0
   windows_poller_count=0
   ```

6. Keep Pink on the Windows cable for the whole probe and restore path. No hub
   move and no keyboard typing are expected for `012`.
7. Start camera/video capture before the flash. The camera must see the built-in
   screen.

## Operator Prompt

Use `say` only for the display observation window:

```bash
say 'N PINK display window now. Keep Pink on the Windows cable. Watch for E X P O S E D 6 SHELL and PINK DISPLAY, then tell me exactly what the screen shows.'
```

If the restore window arrives and the operator has not reported the screen:

```bash
say 'N PINK restore window. Keep Pink on the Windows cable. Tell me whether it ever showed E X P O S E D 6 SHELL or PINK DISPLAY.'
```

## Windows Drill

Preferred local wrapper after claims are in place:

```bash
scripts/run-n-pink-static-d6-display-012-attended.sh --execute
```

The wrapper is dry-run by default. In execute mode it verifies the staged hash,
checks for stale pollers, requires the three N-PINK filesystem locks, starts
the Windows drill, waits for `fastboot-reboot-after-probe.txt`, then speaks the
display-window prompt. The underlying Windows command is:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-static-d6-display-discriminator-012 `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-static-d6-display-discriminator-012\boot.img `
  -ExpectedProbeSha256 415983f222fb5c4da75a3266f914d336d2203bfdd2a2060be8ce6c5a9224e5b8 `
  -ExpectedProbeResult Fastboot `
  -FastbootWaitSeconds 600 `
  -AdbWaitSeconds 300
```

Do not lower `-FastbootWaitSeconds`: `012` has a 320 second no-handoff dwell,
a 13 second payload dispatch delay, and a 240 second static display hold.

## Proof

Positive proof requires all of:

- Camera/operator evidence of the built-in panel showing `EXPOSE D6 SHELL`.
- Camera/operator evidence of `PINK DISPLAY` on the same static surface.
- The wrapper observes the expected fastboot return.
- Stock `boot_a` restore returns Android on serial `003163628001520`.
- Local Windows evidence review passes with `probe_fastboot_ok=True` and
  `restore_boot_ok=True`.

## Disproof

Treat any of these as a negative or blocked result:

- No built-in Expose D6 shell text.
- Built-in text appears but it is only the older `EXPOSE D3 DRM` primer shape.
- Wrong serial or more than one Windows fastboot/ADB target.
- Probe image hash mismatch.
- Restore does not return stock Android.
- The run needs recovery beyond stock `boot_a` restore.

## Post-Run Evidence

After the drill and stock restore:

1. Export/copy/review the Windows drill evidence.
2. Record the drill directory, zip path, zip SHA-256, review directory, review
   `status`, `gap_count`, `probe_fastboot_ok`, and `restore_boot_ok` in a new
   result note.
3. Update `docs/d6-fleet/lanes/n-pink.md`, `docs/d6-fleet/board.md`, and
   `docs/d6-fleet/operator-action-log.md` whether the run passes, fails, or
   blocks.
4. Release N-PINK filesystem locks and board claims after stock state or a
   recovery blocker is documented.
5. If the static D6 banner is visible, prepare the next volatile keyboard-shell
   successor. If it is not visible, do not rerun `012` unchanged.
