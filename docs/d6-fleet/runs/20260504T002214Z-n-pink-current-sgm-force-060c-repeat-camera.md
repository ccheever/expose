# 20260504T002214Z N-PINK Current SGM Force 060c Repeat Camera

Lane: `N-PINK`
Attention: attended
Status: passed

## Capsule

- `lane_id`: `N-PINK`
- `attention_class`: attended
- `device`: Nothing Phone (4a) Pro Pink, serial `003163628001520`, stock Android on slot `_a`
- `host`: Windows bench `DESKTOP-L4B2E3H` via `ssh cchee@100.85.26.90`
- `topology`: Windows bench control cable; operator screen observation requested; no powered hub and no keyboard
- `artifact`: current-Pink-stock rebuild `bootimg-d6-pink-current-rm69260-sgm-force-hid-060c`
- `windows_artifact_path`: `C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-sgm-force-hid-060c\boot.img`
- `boot_img_sha256`: `bd334a2490a62f076d9f745bc4b39faff9a7544de5b739ab59ccff338cb9102e`
- `stock_input_sha256`: `ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87`
- `artifact_manifest_sha256`: `c3b51e2d5444538b44bfd8e95d0140e00d2594d529c809a560ca1a0a6b290f43`
- `build_note`: `docs/d6-fleet/runs/20260504T000155Z-n-pink-current-stock-060c-build-001.md`
- `writes`: flashes `boot_a` only through `scripts/run-nothing-phone-persistent-boot-a-handoff-drill.ps1`, then restores stock `boot_a`; no metadata, userdata, init_boot, service-tool, or EDL write
- `expected_probe_result`: `Fastboot`
- `board_claims`: `operator`, `windows-bench-usb`, `sacrificial-installed-boot`
- `serial_pinning`: `-Serial 003163628001520`
- `cross_lane_dependency`: follow-up to the historical `060c` photo-positive repeat; this removes the old-stock-input confound but still does not test keyboard input or persistence

## Command

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-current-sgm-force-060c-repeat-camera `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-sgm-force-hid-060c\boot.img `
  -ExpectedProbeSha256 bd334a2490a62f076d9f745bc4b39faff9a7544de5b739ab59ccff338cb9102e `
  -ExpectedProbeResult Fastboot `
  -FastbootWaitSeconds 180 `
  -AdbWaitSeconds 240
```

## Result

Passed. The drill reached bootloader fastboot after the no-handoff probe, restored stock `boot_a`, and returned to stock Android.

```text
drill_dir=C:\Users\cchee\projects\expose\roms-etc\nothing-persistent-boot-drills\20260504T002214Z-n-pink-current-sgm-force-060c-repeat-camera-windows
probe.sha256=bd334a2490a62f076d9f745bc4b39faff9a7544de5b739ab59ccff338cb9102e
expected_probe_result=Fastboot
probe_fastboot_ok=True
restore_boot_ok=True
post_restore_kernel=Linux version 6.6.92-android15-8-g3637f4904cf5-ab13944661-4k (kleaf@build-host)
status=passed
result=persistent boot_a no-handoff bootloader-exit drill completed
```

Evidence export and review:

```text
zip=C:\Users\cchee\projects\expose\roms-etc\nothing-windows-evidence-zips\20260504T002522Z-n-pink-current-sgm-force-060c-repeat-camera.zip
zip_sha256=52a8fb3d9017ee054236248be07097cdb08595d778dace308255ba31cd123b92
local_review=/Users/ccheever/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260504T002542Z
review_status=passed
gap_count=0
```

## Interpretation

This proves the current-Pink-stock rebuilt `060c` image has clean installed-mode recovery behavior on Pink. It also keeps the photo-positive historical result on the same payload shape but without the old stock-input mismatch. It is still not D6: there is no USB keyboard input, no interactive shell, no persistent rootfs write/readback, and no power-cycle persistence proof.

If the operator confirms a visible Expose panel during this second run, update this note with the observation. Even without that observation, the first historical run in this attended window produced a photo of the built-in panel showing `EXPOSE D3 DRM`.
