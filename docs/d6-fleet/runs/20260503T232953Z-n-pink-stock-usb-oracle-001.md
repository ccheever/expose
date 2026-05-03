# 20260503T232953Z N-PINK Stock USB Oracle 001

Lane: `N-PINK`
Attention: unattended
Status: passed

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

## Executed Command

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\capture-nothing-phone-pink-stock-android-usb-state.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-stock-usb-oracle-001
```

## Result

Passed. The no-flash Windows bench capture stayed on stock Android over the existing control cable and copied locally to:

`roms-etc/nothing-pink-stock-android-usb-state/20260503T233038Z-n-pink-stock-usb-oracle-001/`

Remote script summary:

```text
timestamp_utc=20260503T233038Z
output_dir=C:\Users\cchee\projects\expose\roms-etc\nothing-pink-stock-android-usb-state\20260503T233038Z-n-pink-stock-usb-oracle-001
adb_visible=True
manifest_sha256=609ee565eac690e9406a09269b909d54f5713818d6a308d608418d11c48b6615
status=passed
```

Key facts:

- `boot-state.txt`: slot `_a`, verified boot `orange`, `sys.boot_completed=1`, Android fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`, bootimage fingerprint `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2602042215:user/release-keys`, kernel `6.6.92-android15-8-g3637f4904cf5-ab13944661-4k`.
- `dumpsys-usb.txt`: `port0` connected as `current_mode=ufp`, `power_role=sink`, `data_role=device`; role combinations are `{source,host}` and `{sink,device}`; `can_change_mode=true`, `can_change_power_role=false`, `can_change_data_role=false`.
- `dumpsys-usb.txt` device manager: connected/configured as stock gadget posture with `host_connected=false`, `source_power=false`, `sink_power=true`, and `usb_charging=true`.
- `sys-class-typec.txt` and `sys-class-usb-role.txt`: unrooted Android could list role-switch names but could not read/write the protected role/typec state needed to force host mode.
- `soc-ssusb-listing.txt`: `a600000.ssusb` bound to `msm-dwc3`, `a600000.dwc3` bound to `dwc3`, with `gadget.0`, `udc`, and role-switch directories but no stock no-hub xHCI host posture.
- `soc-pmic-glink-listing.txt`: PMIC GLINK and its `qcom,ucsi`, `qcom,altmode`, and `qcom,battery_charger` children are bound in stock Android.

Conclusion: this is useful as a Pink/Windows stock USB oracle for Clear/Silver host-role comparison, but it is not D6 proof. It proves no same-boot control, display text, keyboard shell, or persistent rootfs behavior.
