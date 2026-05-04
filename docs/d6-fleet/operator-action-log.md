# D6 Fleet Operator Action Log

Updated: 2026-05-04T00:05:42Z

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
| N-PINK | Run `n-pink-sgm-force-060c-repeat-camera` with operator/camera capture, then verify stock restore. | This repeats the only Pink installed-mode image with a prior transient visible-rainbow clue; it can turn that clue into useful evidence without metadata/userdata writes. | Historical Windows artifact exists with SHA `51a2195a634871545c5926c1ebf50ced0da6fa4fa84187634667ed94fab74f83`; current-stock alternate is also staged with SHA `bd334a2490a62f076d9f745bc4b39faff9a7544de5b739ab59ccff338cb9102e`; board claims and locks must be taken first. |
| P-GREEN | Run the semi-attended locked bootloader baseline and confirm Android recovery only if automation does not return cleanly. | This captures Green's fastboot slot, lock state, bootloader/baseband versions, and partition sizes before any unlock or flash. | Use `docs/d6-fleet/runs/20260503T233302Z-p-green-bootloader-baseline.md`; reviewer `scripts/review-pixel-10-pro-xl-bootloader-state.sh` is committed. |
| P-GREEN | Run the attended unlock and official restore-proof capsule. Confirm `fastboot flashing unlock` on the phone, then complete enough Android setup to re-enable and authorize USB debugging after the wipe. | Green cannot become the sacrificial Pixel acceleration lane until the physical unit has a proven unlock and restore path. | Bootloader baseline reviewed as PASS; use `docs/d6-fleet/runs/20260503T234813Z-p-green-unlock-restore-proof.md`; restore and bootloader reviewers are committed. |
| P-GREEN | Run the post-restore qualification smoke and be ready for Power+Volume Down only if automatic stock `init_boot` restore does not return Android. | This reproduces the known Porcelain common/GKI plus `init_boot` wrapper path on Green before Green takes role/VBUS/xHCI or storage risk. | Unlock/restore proof reviewed as PASS; use `docs/d6-fleet/runs/20260503T233414Z-p-green-qualification-smoke.md`. |
| P-GREEN | If P-MUSTANG 017 justifies Green follow-up, move Green from the build-machine USB cable to the powered hub/keyboard during the switch window and observe screen text, keyboard LEDs, and input. | This is the physical action needed for the risky Pixel USB-input handoff after Green is admitted and qualified. | P-MUSTANG 017 classified; Green bootloader baseline, unlock/restore proof, and qualification smoke reviewed as PASS; use the Green 017 or MAX77759 handoff capsule selected by the board. |
| P-LAVENDER | Approve a controlled bootloader-baseline capture, then unlock and prove Pixel 10a restore when an official bundle is staged. | Lavender has stock Android identity now; it still needs bootloader-side facts and restore proof before any D6 hardware-diversity probe. | All reads are serial-pinned to `5B281JEA315841`; no Pixel 10a factory/OTA restore bundle is checksum-verified yet. |
| P-MUSTANG | Move Porcelain to the powered hub/keyboard during the 017 60-second switch window, observe display/keyboard LEDs/input, and be ready for Power+Volume Down recovery. | Porcelain already has Pixel D3 display; D6 is blocked on physical keyboard enumeration/input, and 017 targets the orientation/VBUS/root-port split. | Board claims, recovery plan, and the `expose-pixel-direct-role-vbus-rootdiag-017-attended-wait.rc` artifact are ready. |

## Ideas To Revisit

- Run P-GREEN admission in order: bootloader baseline, unlock, restore proof,
  then the prepared common/GKI `init_boot` qualification smoke.
- Keep P-MUSTANG as the controlled Pixel evidence lane and move risky
  persistent `init_boot` or role/VBUS/xHCI experiments to P-GREEN after its
  restore proof.
- Use N-PINK first for the queued historical `060c` camera repeat; keep the
  current-stock `060c` alternate as a separate follow-up, and keep
  hub-from-start, service-tool/EDL, and metadata writes as later separate gates.
- Treat P-LAVENDER `stallion` stock Android facts as real for serial/product
  routing, but still block boot images and D6 probes until the official restore
  bundle and bootloader-side facts are captured.
