# D6 Fleet Operator Action Log

Updated: 2026-05-03T23:36:00Z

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
| N-PINK | Run installed `boot_a`, hub-from-start, service-tool, EDL, or first metadata-write work only while present or after explicit semi-attended recovery approval. | Pink is the sacrificial Nothing lane; these actions can validate risky installed-mode and persistence hypotheses. | Fresh readiness capture, exact image hash, rollback path, and board/lock claims are recorded. |
| P-GREEN | Enter bootloader/unlock flow and prove restore on the physical Green unit. | Green cannot become the sacrificial Pixel acceleration lane until bootloader baseline, unlock transition, restore proof, and the prepared qualification smoke pass. | The stock Android admission capture, bootloader-baseline capsule, and qualification-smoke capsule are committed. |
| P-LAVENDER | Approve a controlled bootloader-baseline capture, then unlock and prove Pixel 10a restore when an official bundle is staged. | Lavender has stock Android identity now; it still needs bootloader-side facts and restore proof before any D6 hardware-diversity probe. | All reads are serial-pinned to `5B281JEA315841`; no Pixel 10a factory/OTA restore bundle is checksum-verified yet. |
| P-MUSTANG | Move Porcelain to the powered hub/keyboard during the 017 60-second switch window, observe display/keyboard LEDs/input, and be ready for Power+Volume Down recovery. | Porcelain already has Pixel D3 display; D6 is blocked on physical keyboard enumeration/input, and 017 targets the orientation/VBUS/root-port split. | Board claims, recovery plan, and the `expose-pixel-direct-role-vbus-rootdiag-017-attended-wait.rc` artifact are ready. |

## Ideas To Revisit

- Run P-GREEN admission in order: bootloader baseline, unlock, restore proof,
  then the prepared common/GKI `init_boot` qualification smoke.
- Keep P-MUSTANG as the controlled Pixel evidence lane and move risky
  persistent `init_boot` or role/VBUS/xHCI experiments to P-GREEN after its
  restore proof.
- Use N-PINK for installed-mode Nothing experiments that might reduce Clear's
  manual handoff assumptions, but do not let Pink service-tool work consume
  time unless it names a recovery or D6-blocker signal.
- Treat P-LAVENDER `stallion` stock Android facts as real for serial/product
  routing, but still block boot images and D6 probes until the official restore
  bundle and bootloader-side facts are captured.
