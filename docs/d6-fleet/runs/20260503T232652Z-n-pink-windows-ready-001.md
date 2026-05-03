# 20260503T232652Z N-PINK Windows Ready 001

Lane: `N-PINK`
Attention: unattended
Status: positive readiness, no flash

## Capsule

- `lane_id`: `N-PINK`
- `attention_class`: unattended
- `device`: Nothing Phone (4a) Pro Pink, serial `003163628001520`, expected slot `_a`, expected post-run state unchanged stock Android/ADB, fastboot, or known Windows `9008` observation
- `host`: Windows bench `DESKTOP-L4B2E3H` via `ssh cchee@100.85.26.90`; Windows platform tools under `C:\Users\cchee\Android\platform-tools`
- `topology`: existing Windows bench USB cable, no hub move, no keyboard, no service-tool GUI, no EDL action
- `artifact`: no boot image; script-only passive session using `scripts/run-nothing-phone-pink-windows-bench-session.ps1` without `-RunInstalledBootDrill`
- `writes`: none; read-only inventory only
- `timeout`: bounded SSH command; no recovery action beyond recording observed state
- `restore`: no restore command planned; stock `boot_a` and `init_boot_a` hashes are checked by the readiness capture
- `proof`: no-drill session zip exported by the Windows script and local `scripts/review-nothing-phone-pink-windows-bench.sh --zip <zip>` reports `status=passed`, with serial `003163628001520` visible in Android/ADB or a documented fastboot/EDL state
- `disproof`: readiness gaps, wrong serial, phone absent from ADB/fastboot/9008, missing stock restore images, or any prompt/GUI/manual action needed
- `board_claims`: `windows-bench-usb`
- `cross_lane_dependency`: uses N-CLEAR only as the current integration lane context; no Clear evidence is counted as Pink proof
- `serial_pinning`: Windows scripts pass `-Serial 003163628001520` and use `adb -s 003163628001520` / `fastboot -s 003163628001520` for device-specific operations
- `stop_conditions`: serial mismatch; board or lock conflict; Windows SSH unreachable; script attempts a flash or service-tool action; unexpected operator-required prompt; phone invisible with no passive evidence
- `post_run_board_update`: update this run note, `docs/d6-fleet/lanes/n-pink.md`, and the N-PINK board row whether the result passes, fails, or blocks

## Planned Command

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-pink-windows-bench-session.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-windows-ready-001
```

## Result

The no-flash Windows bench wrapper passed.

- Windows session: `C:\Users\cchee\projects\expose\roms-etc\nothing-pink-windows-bench-sessions\20260503T232902Z-n-pink-windows-ready-001`
- Pre-capture: `C:\Users\cchee\projects\expose\roms-etc\nothing-pink-windows-bench-state\20260503T232902Z-n-pink-windows-ready-001-pre`
- Post-capture: `C:\Users\cchee\projects\expose\roms-etc\nothing-pink-windows-bench-state\20260503T232912Z-n-pink-windows-ready-001-post`
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260503T232922Z-n-pink-windows-ready-001.zip`
- Zip SHA-256: `4bf142be79ad97eef2dd5de1e8615b2c87197dd80f512a8d8dd944525d3ee9d4`
- Local review: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260503T232935Z`
- Review status: `passed`, `gap_count=0`

Both bundled captures observed Pink in Android/ADB, not fastboot or EDL. The
review recorded serial `003163628001520`, product `FroggerPro`, boot completed
`1`, slot `_a`, and the expected stock `boot_a` and `init_boot_a` hashes. This
is a readiness result only; it does not run or validate a D6 payload.
