# D6 Fleet Operator Action Log

Updated: 2026-05-04T00:58:09Z

This log collects actions that need operator presence, physical access, or
screen observation while the D6 fleet board is running with the operator away.
It is intentionally narrower than the board: it lists things a human can do
when back at the bench.

## Waiting For Operator

| Lane | Action | Why It Matters | Preconditions |
| --- | --- | --- | --- |
| N-CLEAR | Move Clear from the Mac fastboot/control cable to the powered hub and type the D6 shell-session commands when display text is repeatable. | This is the proven keyboard topology needed for D4/D6 input on the Nothing integration lane. | A named display candidate has produced repeatable visible text and a run capsule exists. |
| N-CLEAR | Approve or reject the first Nothing `metadata` rootfs write. | D6 persistence is blocked until the selected target is explicitly signed off and recoverable. | `docs/nothing-rootfs-target-decision.md` is current, stock baseline is fresh, and the board claims the destructive-write resource. |
| N-SILVER | Confirm whether Silver is physically recovered if it remains absent after the packet-DCS instability. | Silver is the controlled display-telemetry lane, but it may need physical recovery or cable attention before another probe. | A serial-pinned build-machine passive transport check shows it is absent from ADB/fastboot/ACM. |
| N-PINK | Run the staged Pink keyboard/display installed drill with operator camera capture and, likely, powered hub/keyboard handling. | Pink now has attended installed-mode built-in display text; the fastest remaining D6 gap on this lane is proving keyboard/input evidence on the same visible path. | Use `docs/d6-fleet/runs/20260504T003413Z-n-pink-current-keyboard-host-build-001.md`; staged image SHA is `2ac80bfce668446df8e3c60dd466a43bd833772ce7dcf7b77de1527a4877ba26`; choose direct-cable vs powered-hub topology before flashing. |
| P-GREEN | Reconnect Green after setup/USB-debugging authorization, or manually place it in bootloader, then complete post-restore stock and unlocked bootloader captures. | The operator confirmed unlock and the official restore transcript reviewed PASS, but the phone disappeared from ADB/fastboot before post-restore recaptures. | Use `docs/d6-fleet/runs/20260504T004443Z-p-green-unlock-restore-proof-run.md`; restore run `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/restore-runs/20260504T004535Z` reviewed `result=PASS`. |
| P-GREEN | Run the post-restore qualification smoke and be ready for Power+Volume Down only if automatic stock `init_boot` restore does not return Android. | This reproduces the known Porcelain common/GKI plus `init_boot` wrapper path on Green before Green takes role/VBUS/xHCI or storage risk. | Post-restore stock and unlocked bootloader recaptures must pass first; then use `docs/d6-fleet/runs/20260503T233414Z-p-green-qualification-smoke.md`. |
| P-GREEN | If P-MUSTANG 017 justifies Green follow-up, move Green from the build-machine USB cable to the powered hub/keyboard during the switch window and observe screen text, keyboard LEDs, and input. | This is the physical action needed for the risky Pixel USB-input handoff after Green is admitted and qualified. | P-MUSTANG 017 classified; Green bootloader baseline, unlock/restore proof, and qualification smoke reviewed as PASS; use the Green 017 or MAX77759 handoff capsule selected by the board. |
| P-LAVENDER | Approve a controlled bootloader-baseline capture, then unlock and prove Pixel 10a restore when an official bundle is staged. | Lavender has stock Android identity now; it still needs bootloader-side facts and restore proof before any D6 hardware-diversity probe. | All reads are serial-pinned to `5B281JEA315841`; no Pixel 10a factory/OTA restore bundle is checksum-verified yet. |
| P-MUSTANG | No pending operator action. Keep Porcelain on stock Android as the controlled Pixel evidence unit. | 017 has already classified the root-hub/no-downstream split and restored stock `init_boot_b`; repeating the Porcelain role ladder is not useful. | A new source-backed P-MUSTANG variable must be named before any further Porcelain phone work. |

## Ideas To Revisit

- Continue P-GREEN admission by closing post-restore stock/bootloader recaptures,
  then the prepared common/GKI `init_boot` qualification smoke. The unlock and
  official restore transcript passed at 2026-05-04T00:45Z.
- Keep P-MUSTANG as the controlled Pixel evidence lane and move risky
  persistent `init_boot` or role/VBUS/xHCI experiments to P-GREEN after its
  restore proof.
- Use N-PINK next for the staged keyboard/display convergence run based on the
  photo-proven `060c` display shape; keep service-tool/EDL and metadata writes
  as later separate gates.
- Treat P-LAVENDER `stallion` stock Android facts as real for serial/product
  routing, but still block boot images and D6 probes until the official restore
  bundle and bootloader-side facts are captured.
