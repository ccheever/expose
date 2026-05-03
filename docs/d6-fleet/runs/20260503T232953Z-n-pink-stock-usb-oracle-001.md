# 20260503T232953Z N-PINK Stock USB Oracle 001

Lane: `N-PINK`
Attention: unattended
Status: planned

## Capsule

- `lane_id`: `N-PINK`
- `attention_class`: unattended
- `device`: Nothing Phone (4a) Pro Pink, serial `003163628001520`, expected stock Android on slot `_a`
- `host`: Windows bench `DESKTOP-L4B2E3H` via `ssh cchee@100.85.26.90`
- `topology`: existing Windows bench control cable, no powered hub, no keyboard, no cable move
- `artifact`: no boot image; script-only passive stock Android capture using `scripts/capture-nothing-phone-pink-stock-android-usb-state.ps1`
- `writes`: read-only inventory; temporary `/data/local/tmp/*.sh` helper scripts only, removed by the capture script
- `timeout`: bounded SSH command; no recovery action planned
- `restore`: none; phone should remain in stock Android
- `proof`: copied stock Android USB oracle directory has `summary.txt` with `status=passed`, `adb_visible=True`, and serial `003163628001520`
- `disproof`: ADB unavailable, wrong serial, script exits nonzero, or any physical/operator action required
- `board_claims`: `windows-bench-usb`
- `cross_lane_dependency`: intended for comparison with Clear/Silver USB host findings only; it is not D6 proof
- `serial_pinning`: `-Serial 003163628001520`; all targeted ADB shell commands use `adb -s 003163628001520`
- `stop_conditions`: serial mismatch; board or lock conflict; missing ADB; prompt/operator action; any script change that flashes, reboots, or uses service tooling
- `post_run_board_update`: update this run note, `docs/d6-fleet/lanes/n-pink.md`, and the N-PINK board row

## Planned Command

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\capture-nothing-phone-pink-stock-android-usb-state.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-stock-usb-oracle-001
```

## Result

Pending.
