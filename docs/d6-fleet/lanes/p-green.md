# P-GREEN: Pixel 10 Pro XL Green

Updated: 2026-05-03T23:30:04Z
Agent: Codex P-GREEN

## Current State

- Device: Pixel 10 Pro XL Green
- Serial: `63180DLCQ000AN` (box SN confirmed as ADB transport serial)
- Host: `build-machine`
- Active slot: `_a` from stock Android property; fastboot slot capture still pending
- Stock baseline: `google/mustang/mustang:16/CP1A.260305.018/14887507:user/release-keys`
- D-level reached: admission only; no D6 probe authorized on this physical unit
- Risk role: sacrificial-after-admission
- Restore path: not proven on this physical unit
- Last known good state: stock Android ADB-visible on `build-machine`, locked bootloader properties, verified boot green, `flash_locked=1`

## Current Blocker

P-GREEN is not yet an active D6 probe lane because the bootloader-side baseline,
unlock transition, and restore path have not been proven for this physical unit.
The stock Android capture confirms the serial, product, model, slot property,
and fingerprint, but LLP 0134 allows P-GREEN to become the risky Pixel lane
only after admission and a short qualification phase.

## Next Work

- Next unattended: verify staged Pixel factory image compatibility against the captured bootloader/baseband/build facts and prepare a bootloader-baseline capsule.
- Next semi-attended: serial-pinned bootloader baseline capture with automatic return to stock Android.
- Next attended: unlock bootloader only after the bootloader baseline is captured; then prove restore on this physical unit.
- Next aggressive/sacrificial: after admission and qualification, persistent `init_boot`, direct role/VBUS/xHCI, and early Pixel storage/rootfs experiments that Porcelain should not take.
- Work explicitly not worth repeating: copying P-MUSTANG evidence as proof, running D4 role probes before Green admission, or performing Pixel destructive rootfs work before a Pixel rootfs target decision.

## Evidence

| Time | Label | Result | Evidence path | Notes |
| --- | --- | --- | --- | --- |
| 2026-05-03T23:27:11Z | initial lane inventory | blocked | `docs/d6-fleet/lanes/p-green.md` | Lane file created from LLP 0134; transport serial, stock baseline, and restore proof are still missing |
| 2026-05-03T23:29:23Z | stock admission capture | inventory | `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/20260503T232923Z-p-green-admission-stock` | Confirmed serial `63180DLCQ000AN`, product `mustang`, Pixel 10 Pro XL, build `CP1A.260305.018`, slot property `_a`, locked/green boot state; `SHA256SUMS` sha256 `1e65df4c0547df50f88580d41ec1c827fdcf167475dd50db326bbee01ce5fd81` |

## Risks

- Serial/host: `build-machine` hosts multiple phones; every command must pin `63180DLCQ000AN`.
- Recovery: no physical-unit restore proof exists yet; custom probes, persistent writes, and bootloader unlock are blocked until the remaining admission captures are complete.
- Display: P-GREEN inherits no D3 proof from Porcelain until reproduced on this unit.
- Input: P-GREEN should eventually take risky Pixel USB role/VBUS/xHCI work, but only after admission and qualification.
- Storage: no Pixel rootfs target decision exists; destructive metadata/userdata work is blocked.
