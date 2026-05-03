# D6 Fleet Operator Action Log

Updated: 2026-05-03T23:31:21Z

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
| P-GREEN | Enter bootloader/unlock flow and prove restore on the physical Green unit. | Green cannot become the sacrificial Pixel acceleration lane until bootloader baseline, unlock transition, and restore proof exist. | The stock Android admission capture is committed and a serial-pinned bootloader-baseline capsule is prepared. |
| P-LAVENDER | Respond to any USB debugging, bootloader, or screen prompt needed for the first full stock capture. | Lavender needs actual product/build/display/storage facts before it can become a D6 hardware-diversity lane. | No active build-machine ADB/fastboot claim conflicts; all reads are serial-pinned to `5B281JEA315841`. |
| P-MUSTANG | Observe screen and keyboard/Caps Lock behavior for the next source-backed Pixel D4 role/VBUS/xHCI run. | Porcelain already has Pixel D3 display; D6 is blocked on physical keyboard enumeration/input. | A successor run names a sharper proof/disproof signal than the closed stock-role and ladder attempts. |

## Ideas To Revisit

- Prepare a serial-pinned P-GREEN bootloader-baseline capsule that does not
  unlock or flash, then ask the operator only for the unlock/restore window.
- Keep P-MUSTANG as the controlled Pixel evidence lane and move risky
  persistent `init_boot` or role/VBUS/xHCI experiments to P-GREEN after its
  restore proof.
- Use N-PINK for installed-mode Nothing experiments that might reduce Clear's
  manual handoff assumptions, but do not let Pink service-tool work consume
  time unless it names a recovery or D6-blocker signal.
- Treat P-LAVENDER public `stallion` information as a search hint only until
  the full stock capture confirms build, storage, display, and restore facts.
