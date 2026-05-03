# P-LAVENDER: Pixel 10a Lavender

Updated: 2026-05-03T23:29:51Z
Agent: Codex P-LAVENDER lane

## Current State

- Device: Pixel 10a Lavender
- Serial: unknown; pending first ADB or fastboot handshake
- Host: `build-machine`
- Active slot: unknown
- Stock baseline: unknown
- D-level reached: admission only; no D6 probes authorized
- Risk role: hardware-diversity-after-admission
- Restore path: none proven for this physical unit
- Last known good state: physically attached to `build-machine` per LLP 0126, but transport identity has not yet been captured

## Current Blocker

P-LAVENDER cannot run D6 probes, flashing, or destructive storage work until its actual transport serial, codename/product, stock build, active slot, bootloader state, unlock state, and restore path are recorded. It also must not inherit `mustang` assumptions from the Pixel 10 Pro XL lanes because Pixel 10a may differ in boot chain, display, storage, USB role behavior, and factory-image target.

## Next Work

- Next unattended: run `docs/d6-fleet/runs/20260503T232951Z-p-lavender-stock-admission.md` after the active `P-GREEN` build-machine ADB/fastboot claim clears.
- Next semi-attended: if the phone is not visible over ADB/fastboot, wait for operator USB debugging, bootloader, or screen-state confirmation.
- Next attended: bootloader unlock or Android setup actions only if admission evidence shows the unit needs manual setup.
- Next aggressive/sacrificial: none until admission and restore proof pass.
- Work explicitly not worth repeating: Pixel 10 Pro XL `mustang` D4 probes, `mustang` restore assumptions, destructive writes, or any stage0 boot image before Pixel 10a stock and restore facts exist.

## Evidence

| Time | Label | Result | Evidence path | Notes |
| --- | --- | --- | --- | --- |
| 2026-05-03T23:27:19Z | initial lane inventory | admission-blocked | `docs/d6-fleet/lanes/p-lavender.md` | Inventory file created before any phone command; serial/product/restore remain unknown. |
| 2026-05-03T23:29:51Z | `p-lavender-stock-admission-001` capsule | queued | `docs/d6-fleet/runs/20260503T232951Z-p-lavender-stock-admission.md` / `scripts/capture-pixel-10a-stock-admission.sh` | Read-only transport identity capture is prepared; blocked on P-GREEN's active build-machine claim. |
| 2026-05-03T23:29:51Z | Pixel 10a stock-findings LLP | draft | `llp/0135-pixel-10a-initial-stock-findings.research.md` | Public codename/build reports recorded as hypotheses; device-specific facts remain pending. |

## Risks

- Serial/host: `build-machine` has multiple attached phones; no target command may run until P-LAVENDER's actual serial is captured and pinned.
- Recovery: no Pixel 10a stock factory image or restore proof is recorded yet.
- Display: hardware may differ from `mustang`; no display path should be assumed.
- Input: USB role behavior may differ from `mustang`; no powered-hub or keyboard probe is authorized during admission.
- Storage: no storage layout or rootfs target decision exists for Pixel 10a.
