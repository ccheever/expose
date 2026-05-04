# 20260503T234030Z N-PINK SGM Force 060c Repeat Camera

Lane: `N-PINK`
Attention: attended
Status: split, recovered

## Capsule

- `lane_id`: `N-PINK`
- `attention_class`: attended
- `device`: Nothing Phone (4a) Pro Pink, serial `003163628001520`, expected stock Android on slot `_a`
- `host`: Windows bench `DESKTOP-L4B2E3H` via `ssh cchee@100.85.26.90`
- `topology`: existing Windows bench control cable; operator camera or direct visual observation required; no powered hub and no keyboard for this repeat
- `artifact`: Clear-built installed-mode image `bootimg-d6-clear-drm-rm69260-sgm-force-hid-060c`
- `local_artifact_path`: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-sgm-force-hid-060c/boot.img`
- `windows_artifact_path`: `C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-clear-drm-rm69260-sgm-force-hid-060c\boot.img`
- `boot_img_sha256`: `51a2195a634871545c5926c1ebf50ced0da6fa4fa84187634667ed94fab74f83`
- `artifact_manifest_sha256`: `9d78bb63c7a7382703e7eb9d874c652dfd19ed5a5173e46463d42334e61b3223`
- `stock_input_note`: built from OTA boot hash `119191c2641ab69d329200b5af3046a03e0d25e85d7b7947ec667fe6ee7377d4`, not the current Pink readback hash; this exact image already passed Pink installed-mode flash/restore on 2026-04-29
- `writes`: flashes `boot_a` only through `scripts/run-nothing-phone-pink-windows-bench-session.ps1 -RunInstalledBootDrill`, then restores stock `boot_a`; no metadata, userdata, init_boot, service-tool, or EDL write
- `timeout`: wrapper-bounded installed drill; operator stops if the phone leaves expected bootloader/Android states or if a recovery prompt appears
- `restore`: Windows wrapper restores stock `boot_a` from the staged Pink readback image; fallback is LLP 0113 service-tool path with `Flash Userdata` unchecked
- `proof`: exported evidence zip reviews cleanly with `probe_fastboot_ok=True`, `restore_boot_ok=True`, stock post-restore hashes, and a timestamped photo/video or operator log showing whether Expose rainbow/text appeared and for how long
- `disproof`: no visible panel state, display visible only too briefly to capture/describe, wrapper review fails, wrong serial, stock restore fails, or any manual recovery is required
- `board_claims`: `operator`, `windows-bench-usb`, `sacrificial-installed-boot`
- `cross_lane_dependency`: repeats the only Pink run with a documented physical visibility clue; it does not write the D6 rootfs or test keyboard input
- `serial_pinning`: `-Serial 003163628001520`; all Windows scripts must target this serial
- `stop_conditions`: serial mismatch; board or lock conflict; operator not present; missing staged image or SHA mismatch; unexpected EDL/9008; request to write `metadata`, `userdata`, `init_boot`, `vendor_boot`, `dtbo`, or `vbmeta`
- `post_run_board_update`: update this run note, `docs/d6-fleet/lanes/n-pink.md`, `docs/nothing-phone-4a-pro-pink-windows-bench.md`, and the N-PINK board row

## Basis

`bootimg-d6-clear-drm-rm69260-sgm-force-hid-060c` previously ran on Clear/macOS with same-boot HID evidence, then on Pink/Windows as an installed `boot_a` drill. The Pink run passed recovery review and the operator saw the Expose rainbow screen briefly, but there was no camera capture, no durable Pink same-boot telemetry, and no stable D3/D6 claim.

Reference evidence:

- Pink installed run: `roms-etc/nothing-windows-evidence-zips/20260429T205708Z-bootimg-d6-pink-rm69260-sgm-force-060c-installed.zip`, SHA-256 `c019bf6556a2c57f7cf863f6eb86fecd6df7e265c663a2d6fb665cd644fc66d1`
- Post-observation readiness: `roms-etc/nothing-windows-evidence-zips/20260429T210542Z-pink-post-rainbow-observation-001.zip`, SHA-256 `83968b3860deffc0fb7e6c1dee9ea761fe100beeba9888d7f973af07f686f76b`
- Current readiness: `docs/d6-fleet/runs/20260503T232652Z-n-pink-windows-ready-001.md`
- Static candidate audit: `docs/d6-fleet/runs/20260503T233742Z-n-pink-static-candidate-audit-001.md`

## Staging Check

Before the attended window, verify the Windows artifact exists and matches the expected SHA. If it is absent, stage the local artifact directory to:

```text
C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-clear-drm-rm69260-sgm-force-hid-060c\
```

Do not run the drill unless the Windows-side `boot.img` hash is exactly:

```text
51a2195a634871545c5926c1ebf50ced0da6fa4fa84187634667ed94fab74f83
```

Staging check completed 2026-05-03T23:41:59Z without touching the phone:

```text
exists=True
sha256=51a2195a634871545c5926c1ebf50ced0da6fa4fa84187634667ed94fab74f83
path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-clear-drm-rm69260-sgm-force-hid-060c\boot.img
```

Current-stock alternate, built and staged 2026-05-04T00:01:55Z:

```text
label=bootimg-d6-pink-current-rm69260-sgm-force-hid-060c
stock_input_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
boot_img_sha256=bd334a2490a62f076d9f745bc4b39faff9a7544de5b739ab59ccff338cb9102e
manifest_sha256=c3b51e2d5444538b44bfd8e95d0140e00d2594d529c809a560ca1a0a6b290f43
windows_path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-sgm-force-hid-060c\boot.img
run_note=docs/d6-fleet/runs/20260504T000155Z-n-pink-current-stock-060c-build-001.md
```

Prefer the historical `060c` image for the first camera repeat because it is the image tied to the prior transient rainbow observation. Use the current-stock alternate only as a separate follow-up run after a clean historical repeat or a board decision to prioritize stock-input cleanliness over exact reproduction.

## Command

Run only after the board claims and local lock are in place.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-pink-windows-bench-session.ps1 `
  -Serial 003163628001520 `
  -RunInstalledBootDrill `
  -Label n-pink-sgm-force-060c-repeat-camera `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-clear-drm-rm69260-sgm-force-hid-060c\boot.img `
  -ExpectedProbeSha256 51a2195a634871545c5926c1ebf50ced0da6fa4fa84187634667ed94fab74f83
```

## Operator Notes To Capture

- Whether any Expose rainbow/text appears.
- First visible timestamp relative to drill start, approximate duration, and whether it persists long enough for a photo/video.
- Whether the screen goes black, reboots to bootloader, or returns directly to stock Android.
- Any prompts, service-tool activity, EDL/9008 appearance, cable movement, or recovery action.

## Result

Run at 2026-05-04T00:13:14Z as an attended Windows installed-boot drill.

The display proof was positive: the operator captured a photo of the Pink built-in panel showing the Expose rainbow screen with legible text:

```text
EXPOSE D3 DRM
CARD0 KMS SMOKE
3-  -  69260-  -  -
```

The screen later returned to black. This is repeatable attended D3-class built-in display proof for Pink's installed `boot_a` path, not D6: the run had no USB keyboard input, no shell session, no rootfs persistence write/readback, and no Pink same-boot telemetry channel.

The wrapper command used the installed-drill default `ExpectedProbeResult=Android`, but this no-handoff image exits to bootloader fastboot. As a result, the drill summary is marked failed after the probe did not boot Android:

```text
drill_dir=C:\Users\cchee\projects\expose\roms-etc\nothing-persistent-boot-drills\20260504T001324Z-n-pink-sgm-force-060c-repeat-camera-windows
probe.sha256=51a2195a634871545c5926c1ebf50ced0da6fa4fa84187634667ed94fab74f83
probe_boot_ok=False
status=failed
error=Android did not boot after persistent boot_a probe
```

Recovery was completed manually through the drill's own serial-pinned restore command:

```text
"C:\Users\cchee\Android\platform-tools\fastboot.exe" -s 003163628001520 flash boot_a "C:\Users\cchee\projects\expose\roms-etc\NothingPhoneUnbrickFiles\ReadBackFiles-pink-20260428-0024-fresh-bootchain-readback\ReadBack_COM3_0x43cb8c00_boot_a_boot.img"
"C:\Users\cchee\Android\platform-tools\fastboot.exe" -s 003163628001520 reboot
```

The post-restore capture passed:

```text
post_restore_capture=C:\Users\cchee\projects\expose\roms-etc\nothing-pink-windows-bench-state\20260504T001937Z-n-pink-sgm-force-060c-repeat-camera-post-manual-restore
android_serialno=003163628001520
android_boot_completed=1
android_slot_suffix=_a
android_system_fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys
android_verifiedbootstate=orange
readiness_gap_count=0
status=passed
```

Evidence export and review:

```text
zip=C:\Users\cchee\projects\expose\roms-etc\nothing-windows-evidence-zips\20260504T002041Z-n-pink-sgm-force-060c-repeat-camera-manual-restore.zip
zip_sha256=5a6029062fc111a83bd06fcef263c1785ac27d5e41e21be930e7a01e83f2a3a9
local_review=/Users/ccheever/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260504T002112Z
review_status=needs-attention
review_gap=drill status expected passed got failed
```

The review gap is expected for this historical run because the wrapper expected Android instead of bootloader fastboot. The follow-up current-stock run used the direct drill with `-ExpectedProbeResult Fastboot` and passed cleanly; see `docs/d6-fleet/runs/20260504T002214Z-n-pink-current-sgm-force-060c-repeat-camera.md`.
