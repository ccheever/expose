# D6 Fleet Operator Action Log

Updated: 2026-05-04T10:12:00Z

This log collects actions that need operator presence, physical access, or
screen observation while the D6 fleet board is active.
It is intentionally narrower than the board: it lists things a human can do
when back at the bench.

## Waiting For Operator

| Lane | Action | Why It Matters | Preconditions |
| --- | --- | --- | --- |
| N-CLEAR | Move Clear from the Mac fastboot/control cable to the powered hub and type the D6 shell-session commands when display text is repeatable. | This is the proven keyboard topology needed for D4/D6 input on the Nothing integration lane. | A named display candidate has produced repeatable visible text and a run capsule exists; verify `this-mac-usb` is free before moving cables. |
| N-SILVER | If Silver remains visible, run only a board-claimed serial-pinned passive inventory; otherwise physically recover or cable-check it. | Silver is the controlled display-telemetry lane, and the latest passive build-machine ADB listing saw serial `00339362A000940` as Android `device`, but no Silver inventory has run under a current claim. | Do not disturb P-GREEN's shared build-machine claims. A board handoff should precede any serial-pinned Silver inventory; no display probe is queued. |
| N-PINK | Run the staged volatile Pink keyboard shell installed drill with operator camera capture and a powered hub/keyboard attached from the start. | Pink now has attended installed-mode built-in display text; the fastest remaining D6 gap on this lane is proving typed USB keyboard shell commands on the same visible path without spending the first metadata write gate. | Use `docs/d6-fleet/runs/20260504T013951Z-n-pink-volatile-keyboard-shell-run-capsule.md`; staged candidate is `n-pink-current-keyboard-shell-volatile-sgm-003` with SHA `5ac7c539ab1c1bb5f147db00531d20a5a6430a1adf89f18d53e4f61ceccd1de8`; positive banner is the later `EXPOSE D6 SHELL`, not a primer/wrong-banner `EXPOSE D3 DRM`; type `STATUS`, `MARK PINKD6`, `READMARK`, and `DONE` when the shell screen appears. The no-hub display-only run restored cleanly but did not prove display or keyboard input. |
| N-PINK | Approve and run the blocked Pink metadata-rootfs destructive capsule only after the volatile keyboard shell passes. | This is the prepared path to prove `/expose-metadata/d6` rootfs write/readback on the sacrificial Nothing lane, but it spends the fleet-global destructive-write gate. | Use `docs/d6-fleet/runs/20260504T014219Z-n-pink-metadata-rootfs-destructive-capsule.md`; requires target sign-off, `metadata-destructive-write`, fresh Pink pre-write snapshot, staged image SHA `49a95459759487d551f9a657d0edc8804ac323f436700f83862e1b92165a4c61`, and recovery readiness. |
| P-GREEN | When P-GREEN owns the board rows and locks for 018, move Green from the build-machine USB cable to the powered hub/keyboard only after the P-GREEN agent says the `fastboot boot` step is complete. Leave it on the hub through the 018 payload window, then move it back to the build-machine cable when prompted for stock restore. | Green is now ADB-ready on build-machine and the MAX77759 force-path is reviewed negative. The next useful Green phone run is the read-only 018 module/bind audit, which preserves TCPCI/MAX77759, TCPM debugfs, Type-C, DWC3/xHCI, HID/input, and kmsg state without new role writes. | Wait for N-CLEAR/N-PINK/operator handoff and for `operator`, `build-machine-adb-server`, `build-machine-fastboot`, `build-machine-usb-p-green`, `powered-hub-keyboard`, and `pixel-destructive-write` to name P-GREEN with matching filesystem locks. Use `docs/d6-fleet/runs/20260504T092029Z-p-green-module-bind-audit-018-regmap-refresh.md`; no typing is expected for 018. |
| P-GREEN | Be ready for Power+Volume Down only if the P-GREEN agent reports that automatic stock `init_boot` restore did not return Green to Android or fastboot. | The 018 run temporarily flashes active-slot `init_boot` and then restores stock, so recovery readiness is still required even though the payload is read-only with respect to D6 rootfs state. | Do not press buttons preemptively. The agent will ask only after the restore path fails or Green is not visible on the expected build-machine cable. |
| P-GREEN | Approve and run the blocked Pixel metadata-rootfs destructive capsule only after Green proves keyboard input on a non-closed Pixel USB path. | This is the prepared path to prove `/expose-metadata/d6` rootfs write/readback on the sacrificial Pixel lane, but it spends the destructive-write gate and cannot rely on the closed MAX77759 force-path. | Use `docs/d6-fleet/runs/20260504T031100Z-p-green-metadata-rootfs-destructive-capsule.md`; requires keyboard proof, Pixel target sign-off, `metadata-destructive-write`, `pixel-destructive-write`, fresh Green pre-write snapshot, staged wrapper SHA `d70a424c299e031d483a9ef021ffa81f6e45ee0795d402b02fcec20da8ef5c3b`, and recovery readiness. |
| P-LAVENDER | Enable and authorize USB debugging on Lavender after setup, or manually place Lavender in bootloader with Power + Volume Down. | Unlock confirmation and official `CP1A.260405.005` restore proof passed, but the restored phone is still MTP-only on build-machine path `4-2` after the operator's latest unlock-button report; post-restore stock/bootloader recaptures and the staged smoke remain blocked until ADB or fastboot is visible. | Preferred ADB-authorized command: `cd /tmp/expose-p-lavender-watch && ANDROID_SERIAL=5B281JEA315841 FASTBOOT_SERIAL=5B281JEA315841 EXPECTED_ADB_PRODUCT=stallion EXPECTED_FASTBOOT_PRODUCT=stallion scripts/recapture-p-lavender-post-restore-state.sh --execute`. Bootloader-only fallback: same directory/env with `scripts/recapture-p-lavender-post-restore-state.sh --execute --mode bootloader`; then return to stock Android and authorize ADB before qualification can pass. |
| P-MUSTANG | No pending operator action. Keep Porcelain on stock Android as the controlled Pixel evidence unit. | 017 has already classified the root-hub/no-downstream split and restored stock `init_boot_b`; repeating the Porcelain role ladder is not useful. | A new source-backed P-MUSTANG variable must be named before any further Porcelain phone work. |

## Ideas To Revisit

- If only one attended window is available, spend it on the N-PINK `volatile-sgm-003`
  keyboard shell drill first. It is the shortest direct test of visible text
  plus physical keyboard input; P-GREEN and P-LAVENDER ADB/bootloader
  authorization should follow when Pink is not practical or after it closes.
- Treat P-GREEN admission, official restore proof, post-restore recaptures,
  qualification smoke, and a fresh passive stock-Android ADB transport check as
  closed. The next Green phone action is not ADB authorization or another
  MAX77759 force-path run; it is the guarded read-only 018 module/bind audit
  after board claims and locks align.
- Keep P-MUSTANG as the controlled Pixel evidence lane and move risky
  persistent `init_boot` or role/VBUS/xHCI experiments to P-GREEN after its
  restore proof.
- Use the staged P-GREEN D6 metadata-rootfs shell wrapper only after Green
  proves keyboard input through a non-closed Pixel USB path and the
  destructive-write sign-off gates are recorded.
- Use N-PINK next for the staged `volatile-sgm-003` keyboard shell convergence run
  based on the photo-proven `060c` display shape; the latest operator photo
  showed the older `EXPOSE D3 DRM` banner, so the positive target remains
  `EXPOSE D6 SHELL` plus visible keyboard input. Keep service-tool/EDL and
  metadata writes as later separate gates.
- Treat the 2026-05-04 no-hub `volatile-sgm-003` run as recovery-positive but
  D6-negative: Windows review passed after a fresh post-run export, but the
  operator reported black screen during the probe and no keyboard input was
  possible without a hub. Do not rerun Pink for D6 until the powered
  hub/keyboard or an equivalent input topology is attached from the start.
- Treat N-CLEAR AIQE run `152` as a timing/readiness clue: durable readback
  worked, but the payload died while `/dev/dri/card0` was still absent, so it
  is not a display-write input.
- Treat N-CLEAR AIQE run `153` as proof that the long control window and
  durable readback work; its DRM report failed because the build shape lacked
  the corrected RM69260 module closure.
- Treat N-CLEAR AIQE run `154` plus the report analysis as a live-negative
  result for an AIQE-named property on Clear: the report has many DSPP surfaces,
  but no `SDE_DSPP_AIQE_AI_SCALER_V1`, so future phone work needs a different
  source-backed side effect or an explicit boot-chain selector change.
- Treat N-CLEAR run `155` as a real repaint/frame-accounting improvement, not
  a display proof: atomic repaint reached `ok=160 failed=0` and frame count `2`,
  Clear recovered to stock Android, but no built-in text or sustained
  `num_bl_frames` was proven.
- Treat N-CLEAR run `156` as negative for the corrected `sv_bl_scale=65535`
  branch: ACM enumerated, but the serial read was empty, the first `status`
  write failed, the probe returned to fastboot, and serial-pinned reboot
  recovered stock Android. Do not spend operator time on Clear until a different
  display candidate is named.
- Treat N-CLEAR run `157` as negative for stock `SetDimmingEnable(1)` /
  `dimming_dyn_ctrl=1`: the atomic write and foreground latch succeeded, Clear
  recovered to stock Android, and the lower display signals stayed dark
  (`num_bl_frames=0`, userspace `VSYNC=0`, command-DMA frame fields `0000`,
  `actual_brightness=0`). Do not spend operator time on a duplicate Clear or
  Silver dimming-enable run. Follow-up source review confirmed `dimming_min_bl`
  is a separate live stock API/property, but no concrete stock caller/value was
  found, so do not spend operator time on `dimming_min_bl` value guesses unless
  the board explicitly authorizes a non-stock experiment.
- Treat the Clear `metadata` target as approved as of
  2026-05-04T04:26:07Z. This removes the target sign-off blocker only; any
  actual destructive rootfs write still needs a fresh capsule, current board
  claims, and recovery readiness.
- Treat P-LAVENDER `stallion` stock Android, official restore, rootfs bundle,
  and D6 manifest facts as real for serial/product routing, but still block
  boot images and D6 probes until post-restore stock Android and bootloader
  recaptures close. The current watcher includes the D6 audit and still reports
  `FAIL_D6_INCOMPLETE` with 25 gaps while Lavender is MTP-only.
