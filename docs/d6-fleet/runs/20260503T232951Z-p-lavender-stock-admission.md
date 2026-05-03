# 20260503T232951Z P-LAVENDER Stock Admission

Lane: `P-LAVENDER`
Attention: unattended if the phone is already ADB-visible; semi-attended if USB debugging, screen prompts, bootloader entry, or unlock actions are needed
Status: positive stock Android admission capture; bootloader capture and restore proof still pending

## Capsule

- `lane_id`: `P-LAVENDER`
- `label`: `p-lavender-stock-admission-001`
- `device`: Pixel 10a Lavender; serial unknown before the run; expected product/codename not yet proven on hardware
- `host`: `build-machine`
- `topology`: existing physical USB connection on `build-machine`; no cable move, hub attach, keyboard input, or screen observation
- `artifact`: none; stock Android or already-present bootloader transport only
- `writes`: none
- `timeout`: 10 minutes
- `restore`: none required for read-only transport inventory; if a target command cannot be serial-pinned or the phone is not visible, stop without recovery action
- `board_claims`: `build-machine-adb-server`, `build-machine-usb-p-lavender`; claim `build-machine-fastboot` only if fastboot inventory or already-visible fastboot reads are actually needed
- `cross_lane_dependency`: public reports suggest Pixel 10a codename `stallion`, but this run treats that only as a hypothesis until the attached unit reports its own product
- `serial_pinning`: first command may list transports (`adb devices -l`, `fastboot devices`) to discover the pending serial; all target reads after discovery must use `adb -s <p-lavender-serial>` or `fastboot -s <p-lavender-serial>`
- `stop_conditions`: active board/lock conflict, more than one indistinguishable unknown Pixel transport, unauthorized/offline ADB state, product mismatch, missing serial, unexpected reboot, or any prompt requiring screen interaction
- `post_run_board_update`: record success, block, or negative visibility in `docs/d6-fleet/lanes/p-lavender.md`, update `docs/d6-fleet/board.md`, and release locks/claims

## Planned Read-Only Capture

1. Re-read `docs/d6-fleet/board.md` and acquire shared locks outside the repo.
2. From `/home/ccheever/projects/expose` on `build-machine`, run:

   ```sh
   scripts/capture-pixel-10a-stock-admission.sh --label p-lavender-admission
   ```

3. If the script cannot identify exactly one Pixel 10a/stallion ADB candidate,
   stop and record the block; do not guess from the other Pixel lanes.
4. Save evidence under `/home/ccheever/expose-build/firmware/pixel-10a/stock-state/<timestamp>-p-lavender-admission/`.
5. Do not reboot, flash, boot a custom image, unlock the bootloader, or run Pixel 10 Pro XL scripts against this unit.

## Proof

- The run proves admission progress only if it records P-LAVENDER's actual transport serial, product/codename, model, stock fingerprint/build ID, Android slot suffix, bootloader/verified-boot properties, display size/density, and a stock-state evidence path.

## Disproof

- The run is blocked if P-LAVENDER is absent from ADB/fastboot, appears only as unauthorized/offline, cannot be distinguished from P-GREEN/P-MUSTANG, or requires operator action on the screen.

## Result

Completed on `build-machine` from a temporary copy of
`scripts/capture-pixel-10a-stock-admission.sh`, pinned to serial
`5B281JEA315841`.

- Evidence path: `/home/ccheever/expose-build/firmware/pixel-10a/stock-state/20260503T233342Z-p-lavender-admission-final`
- Bundle index: `SHA256SUMS` sha256 `a6e08cec255415f2402048bcd524bec1a94ac35749034d018d17bb995747ee99`
- Serial: `5B281JEA315841`
- Product/model: `stallion` / Pixel 10a
- Platform/SoC: `zumapro` / Tensor G4
- GPU properties: `mali` EGL and Vulkan
- Hardware SKU: `GE1GQ`
- Stock build: `google/stallion/stallion:16/BD6A.251031.001.A4/14430399:user/release-keys`
- Slot from Android: `_a`
- Bootloader state from Android properties: locked, green verified boot, `flash_locked=1`
- Bootloader/baseband properties: `stallion-16.4-14387552`, `g5400i-250922-251029-B-14352203,g5400i-250922-251029-B-14352203`
- Display: `1080x2424`, density `420`, 60 Hz / 120 Hz stock modes
- Storage: Android `/dev/block/by-name` captured slotted boot-chain partitions plus `metadata`, `super`, and `userdata`
- Capture failures: optional `proc-cmdline`; required captures succeeded.

Interpretation: P-LAVENDER passed the stock Android identity part of admission
and confirmed the expected Pixel 10a product is `stallion`, not `mustang`.
It remains blocked on bootloader-side baseline, unlock state transition, a
staged/checksum-verified Pixel 10a restore image, and physical-unit restore
proof before any D6 probe, stage0 smoke, flashing, or destructive Pixel storage
work.
