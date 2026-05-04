# Nothing Phone (4a) Pro - Pink Windows Bench

Operator-facing companion to [LLP 0120](../llp/0120-fastest-path-to-d6-on-device-shell.plan.md) and [LLP 0113](../llp/0113-pink-nothing-phone-recovery-field-guide.guide.md).

## Scope

Pink on Windows is the recovery and installed-mode validation bench.

Use this bench to:

- keep the `NothingFlashTool` / `25111Pro` EDL recovery path warm
- verify Windows USB, ADB, fastboot, stock restore images, and service-tool staging
- run installed `boot_a` flash/restore drills when the probe image and restore image are already prepared
- preserve Windows-side evidence so failures route back to stock Android, bootloader fastboot, or the LLP 0113 recovery procedure

Do not use this bench to chase Windows same-boot control endpoints. Clear/macOS/temporary `fastboot boot` is the current same-boot control route. Reopen Pink/Windows same-boot control only if Clear fails as the D6 lane, or if the D6 recipe explicitly requires installed `boot_a` on Pink.

## Passive Readiness Capture

Run this before a Pink Windows session, after moving restore images, or after changing USB drivers:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\capture-nothing-phone-pink-windows-bench-state.ps1
```

The capture writes to:

```text
roms-etc\nothing-pink-windows-bench-state\<timestamp>-pink-windows-bench-state\
```

It records:

- Windows USB/PnP state for Qualcomm `9008`, Android ADB, fastboot, and Nothing-related devices
- an `observed_device_mode` summary: `android`, `fastboot`, `edl`, or `unknown`
- `adb devices -l` and selected Android properties when Android is visible
- bounded fastboot `getvar` calls only when bootloader fastboot is visible
- hashes for the staged stock `boot_a` and `init_boot_a` restore images
- presence and hashes for the staged service-tool files
- recent `LogFiles*` and `ReadBackFiles*` directories

It does not reboot, flash, enter EDL, launch `NothingFlashTool`, bind a USB gadget, or attempt same-boot control.

Use `-CaptureLogcat` when the extra Android log volume is useful:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\capture-nothing-phone-pink-windows-bench-state.ps1 -CaptureLogcat
```

Use `-FailOnReadinessGap` in automation when missing restore images or tools should fail the job:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\capture-nothing-phone-pink-windows-bench-state.ps1 -FailOnReadinessGap
```

After copying the capture back to the main workspace, review it locally:

```bash
./scripts/review-nothing-phone-pink-windows-bench.sh --no-drill
```

For a complete no-flash bench session on Windows, use the wrapper:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run-nothing-phone-pink-windows-bench-session.ps1
```

That runs passive pre/post captures and exports a reviewable zip. It does not flash unless `-RunInstalledBootDrill` is present. The wrapper summary includes the zip path, zip SHA-256, and the copy-back review command to run on the local review host.

For no-flash wrapper sessions, the exported zip is marked no-drill and will not pull in an unrelated older persistent `boot_a` drill.

2026-04-29 UTC no-flash bench result:

- Windows host `DESKTOP-L4B2E3H` reached `status=passed` for `20260429T051914Z-pink-windows-bench-session`.
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260429T051935Z-pink-windows-bench-session.zip`
- Zip SHA-256: `92eadd3c03a809b5b9299d19208a379ee03500e4c2590c714e2f64dc62ba6ad5`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T052410Z`, `status=passed`, `gap_count=0`
- The review validated both bundled passive captures, marked `no_drill=yes`, and confirmed Android mode with ADB visible on serial `003163628001520`.

2026-04-29 UTC D6 resume readiness result:

- Windows host `DESKTOP-L4B2E3H` reached `status=passed` for `20260429T201639Z-pink-d6-resume-readiness-001`.
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260429T201700Z-pink-d6-resume-readiness-001.zip`
- Zip SHA-256: `44f83c16816139e29225a8269c224daada0aa1d193b0904a19fce406a1d529ee`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T201723Z`, `status=passed`, `gap_count=0`
- The review again validated both passive captures, marked `no_drill=yes`, confirmed Android/ADB on serial `003163628001520`, confirmed slot `_a`, and confirmed staged stock `boot_a` / `init_boot_a` restore hashes.

## Installed `boot_a` Validation

Use the existing persistent `boot_a` drill when the prepared probe image has a known SHA-256 and the stock restore image is staged:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label bootimg-persistent-boot-a-stage0-handoff-001-pink `
  -ExpectedProbeSha256 cefeb5f4ba27a62326bdff6c3ff50e903146117463ce5a799050d438ab93a821
```

For a no-handoff bootloader-exit probe, set the expected result to `Fastboot` and use the exact label/hash for that artifact:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label <prepared-probe-label> `
  -ExpectedProbeSha256 <prepared-probe-boot-img-sha256> `
  -ExpectedProbeResult Fastboot `
  -ExpectedProbeKernelMarker ""
```

The drill writes an evidence directory under:

```text
roms-etc\nothing-persistent-boot-drills\
```

The drill is allowed to write `boot_a` and restore stock `boot_a`. It is not a general partition flasher. Do not point it at `init_boot_a`, `vendor_boot_a`, `dtbo_a`, `vbmeta*`, `userdata`, or service-tool images.

2026-04-29 UTC installed-mode validation result:

- Windows host `DESKTOP-L4B2E3H` reran `bootimg-persistent-boot-a-v0-data-marker-300-001-pink` through the wrapper.
- Probe image SHA-256: `79b0b1147c1ff8ea735406316c841939a7b635c011512c59830abd00e639dcaf`
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260429T054711Z-bootimg-persistent-boot-a-v0-data-marker-300-001-pink.zip`
- Zip SHA-256: `d4fcc8f40d97af7f6468ee7255c25e4ecbc4c4b38033fb8f162a56f77bc17e5c`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T054726Z`, `status=passed`, `gap_count=0`
- The wrapper validated pre/post passive captures, flashed the probe to `boot_a`, observed expected bootloader-fastboot return, restored stock `boot_a`, and returned to stock Android with `restore_boot_ok=True` and `post_restore_kernel` containing `kleaf@build-host`.
- This is a D6-leading installed-mode safety proof, not D6: display, USB keyboard input, and persistent rootfs are still separate gates.

2026-04-29 UTC installed-mode DRM/KMS telemetry image result:

- Probe artifact: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-persistent-boot-a-pink-drm-kms-props-001/boot.img`
- Probe image SHA-256: `ce5f72f69877eaed0a39cca88cfe5962416e4cf7fe9d0d2b3dc76c424d21dff8`
- The image was built from the stock-compatible KMI path with `msm_drm.ko` dependency expansion, no USB control endpoint, no Pink/Windows same-boot control, and bootloader-fastboot exit for restore.
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260429T060738Z-bootimg-persistent-boot-a-pink-drm-kms-props-001.zip`
- Zip SHA-256: `e7f1d951ff049d967eb7617a969baab7dd7ba9f9df39a228cac36fb0b5857dc6`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T060754Z`, `status=passed`, `gap_count=0`
- The wrapper validated pre/post passive captures, flashed the probe to `boot_a`, observed expected bootloader-fastboot return, restored stock `boot_a`, and returned to stock Android with `restore_boot_ok=True`.
- This is an installed-mode recovery proof for the D3-class image, not a D3 display result. The no-handoff `payload_drm*` telemetry did not survive into the copied-back Android log evidence, so it cannot be used to classify the DRM modeset failure or success. Use Clear/macOS same-boot HID or add a durable Expose-side evidence writer before crediting Pink installed-mode display telemetry.

2026-04-29 UTC installed-mode D6 regulator/HID summary safety result:

- Probe artifact: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-regulator-hid-summary-hid-058/boot.img`
- Probe image SHA-256: `851d53dbbbabbf288c893fd23bc5cf8a46fc00e41b3eef497c6748ff04051913`
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260429T203524Z-bootimg-d6-pink-rm69260-regulator-hid-summary-058-installed.zip`
- Zip SHA-256: `143f454c85ecd467897303db97915c2ede4b9971b6f17f9b1107e35d3f5e1548`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T203543Z`, `status=passed`, `gap_count=0`
- The wrapper validated pre/post passive captures, flashed the D6 regulator/HID summary image to `boot_a`, observed expected bootloader-fastboot return with `probe_fastboot_ok=True`, restored stock `boot_a`, and returned to stock Android with `restore_boot_ok=True` and `post_restore_kernel` containing `kleaf@build-host`.
- This proves the current D6-class regulator/HID image is survivable in Pink installed mode. It does not claim Pink/Windows same-boot HID telemetry or physical D3/D6 progress; Clear/macOS remains the live same-boot evidence path.

2026-04-29 UTC installed-mode D6 SGM force safety result:

- Probe artifact: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-sgm-force-hid-060c/boot.img`
- Probe image SHA-256: `51a2195a634871545c5926c1ebf50ced0da6fa4fa84187634667ed94fab74f83`
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260429T205708Z-bootimg-d6-pink-rm69260-sgm-force-060c-installed.zip`
- Zip SHA-256: `c019bf6556a2c57f7cf863f6eb86fecd6df7e265c663a2d6fb665cd644fc66d1`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T205719Z`, `status=passed`, `gap_count=0`
- The wrapper validated pre/post passive captures, flashed the SGM force image to `boot_a`, observed expected bootloader-fastboot return with `probe_fastboot_ok=True`, restored stock `boot_a`, and returned to stock Android with `restore_boot_ok=True` and `post_restore_kernel` containing `kleaf@build-host`.
- This proves the SGM force helper image is also survivable in Pink installed mode. It does not prove Pink/Windows same-boot HID telemetry or a visible panel state; use Clear/macOS evidence for payload results.
- Attended physical observation: during this run, the operator saw the Expose rainbow screen on Pink for a moment. Record this as a transient human-observed visibility signal tied to the `060c` installed-mode run, not as repeatable D3 yet. The run had no Pink/Windows same-boot telemetry, no camera capture, and no durable no-handoff display counter.

2026-05-04 UTC attended D3 `060c` repeat:

- Historical artifact repeat: `bootimg-d6-clear-drm-rm69260-sgm-force-hid-060c`, probe SHA-256 `51a2195a634871545c5926c1ebf50ced0da6fa4fa84187634667ed94fab74f83`.
- Run note: `docs/d6-fleet/runs/20260503T234030Z-n-pink-sgm-force-060c-repeat-camera.md`.
- Operator photo captured the Pink built-in panel showing `EXPOSE D3 DRM` and `CARD0 KMS SMOKE` over the Expose rainbow screen. The screen later returned to black.
- The wrapper used the installed-drill default `ExpectedProbeResult=Android`, so the drill summary marked `status=failed` after the no-handoff probe returned to bootloader fastboot instead of Android. The stock `boot_a` restore was then completed manually with serial-pinned fastboot, and post-restore readiness capture `20260504T001937Z-n-pink-sgm-force-060c-repeat-camera-post-manual-restore` passed with Android on serial `003163628001520`, slot `_a`, stock fingerprint, and `readiness_gap_count=0`.
- Evidence zip: `roms-etc/nothing-windows-evidence-zips/20260504T002041Z-n-pink-sgm-force-060c-repeat-camera-manual-restore.zip`, SHA-256 `5a6029062fc111a83bd06fcef263c1785ac27d5e41e21be930e7a01e83f2a3a9`. Local review `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260504T002112Z` is `needs-attention` only because the original drill summary is marked failed.
- Current-stock repeat: `bootimg-d6-pink-current-rm69260-sgm-force-hid-060c`, probe SHA-256 `bd334a2490a62f076d9f745bc4b39faff9a7544de5b739ab59ccff338cb9102e`, stock input SHA-256 `ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87`.
- Current-stock run note: `docs/d6-fleet/runs/20260504T002214Z-n-pink-current-sgm-force-060c-repeat-camera.md`.
- The current-stock repeat used `run-nothing-phone-persistent-boot-a-handoff-drill.ps1 -ExpectedProbeResult Fastboot`; it passed with `probe_fastboot_ok=True`, `restore_boot_ok=True`, and post-restore kernel `kleaf@build-host`.
- Current-stock evidence zip: `roms-etc/nothing-windows-evidence-zips/20260504T002522Z-n-pink-current-sgm-force-060c-repeat-camera.zip`, SHA-256 `52a8fb3d9017ee054236248be07097cdb08595d778dace308255ba31cd123b92`. Local review `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260504T002542Z` passed with `gap_count=0`.
- This upgrades Pink from a transient rainbow clue to attended D3-class built-in display proof for the installed `boot_a` path. It is still not D6: no USB keyboard input, no interactive shell, no rootfs persistence, no power-cycle proof, and no non-operator reproduction are proven.

2026-04-29 UTC post-rainbow no-flash readiness capture:

- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260429T210542Z-pink-post-rainbow-observation-001.zip`
- Zip SHA-256: `83968b3860deffc0fb7e6c1dee9ea761fe100beeba9888d7f973af07f686f76b`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T210551Z`, `status=passed`, `gap_count=0`
- The review validated two passive captures with `no_drill=yes` and confirmed Pink was back in stock Android/ADB after the transient screen observation.

2026-04-29 UTC installed-mode D6 kickoff snapshot safety result:

- Probe artifact: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-kickoff-snapshot-hid-061/boot.img`
- Probe image SHA-256: `fbf435b8859f9c406a6e921c6699f179c437337a6fa368d1879237cb1b5897d6`
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260429T214117Z-bootimg-d6-pink-rm69260-kickoff-snapshot-061-installed.zip`
- Zip SHA-256: `bd730ab9f781186beb30981885c414a5578792e45c5d977d914cf93629238852`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T214131Z`, `status=passed`, `gap_count=0`
- The wrapper validated pre/post passive captures, flashed the longer-dwell kickoff snapshot image to `boot_a`, observed expected bootloader-fastboot return with `probe_fastboot_ok=True`, restored stock `boot_a`, and returned to stock Android with `restore_boot_ok=True` and `post_restore_kernel` containing `kleaf@build-host`.
- This proves the 150-second kickoff snapshot image is survivable in Pink installed mode. Treat any panel observation during this run as attended physical evidence only when separately recorded by the operator; the Windows bench still has no same-boot telemetry.

Repeat check: `bootimg-d6-pink-rm69260-kickoff-snapshot-061-repeat-002` reran the same staged image and again passed. The copied-back zip `roms-etc/nothing-windows-evidence-zips/20260429T214725Z-bootimg-d6-pink-rm69260-kickoff-snapshot-061-repeat-002.zip` has SHA-256 `0cc636d100945f96e03bd04c76a882663e327f0c3ef46e1c3db5d0200b1aae6c`; local review `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T214738Z` passed with `gap_count=0`, `probe_fastboot_ok=True`, and `restore_boot_ok=True`.

2026-04-29 UTC installed-mode D6 `062` closure safety results:

- `bootimg-d6-clear-drm-rm69260-blocking-commit-hid-062` staged to Windows with probe SHA-256 `4b084bb04b4eca5e3d04387efd43f2484eb7fffb2f8da310de0a02d1e5a84319` and passed as `bootimg-d6-pink-rm69260-blocking-commit-062-installed`.
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260429T215713Z-bootimg-d6-pink-rm69260-blocking-commit-062-installed.zip`
- Zip SHA-256: `488ad73dfcef4c158196f9db1f39be1488702437c2c5616ec78af4ac23a05fd8`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T215731Z`, `status=passed`, `gap_count=0`, `probe_fastboot_ok=True`, `restore_boot_ok=True`
- `bootimg-d6-clear-drm-rm69260-sgm-sde-debugfs-full-hid-062` staged to Windows with probe SHA-256 `3ca8712b3bd2d72e86c34ca3b0765292820928fd9000154eafb655ad937f0640` and passed as `bootimg-d6-pink-rm69260-sgm-sde-debugfs-full-062-installed`.
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260429T220249Z-bootimg-d6-pink-rm69260-sgm-sde-debugfs-full-062-installed.zip`
- Zip SHA-256: `7e6b4bbb4630f54dd04e01a8bf0596fa3de4cca12780d714496eab2e37a36fbf`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T220311Z`, `status=passed`, `gap_count=0`, `probe_fastboot_ok=True`, `restore_boot_ok=True`
- These runs extend Pink installed-mode coverage to the latest blocking-commit and full SGM/SDE debugfs closure images. They do not add Pink same-boot telemetry or a new physical panel observation.

2026-04-30 UTC installed-mode D6 `105`-`107` branch safety results:

- `bootimg-d6-clear-drm-rm69260-pre-null-allplanes-lp-foreground-hid-105` staged to Windows with probe SHA-256 `38b98b5d6b04eac2e995a9d1bc059e9110e034f17257f0d28d36f02afcb38fe0` and passed as `bootimg-d6-pink-rm69260-prenull-allplanes-lp-105-installed`.
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260430T093800Z-bootimg-d6-pink-rm69260-prenull-allplanes-lp-105-installed.zip`
- Zip SHA-256: `224bb35cd760ff36a9a2f6465ab25e59116b2e1ddcea728def2fbaf703b05e25`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260430T093819Z`, `status=passed`, `gap_count=0`, `probe_fastboot_ok=True`, `restore_boot_ok=True`
- `bootimg-d6-clear-drm-rm69260-panel-feature-inventory-hid-106` staged to Windows with probe SHA-256 `8859a11edc1899d8c209cd4add27ecee8d3658e64357cb21003c871195fb03a9` and passed as `bootimg-d6-pink-rm69260-panel-feature-inventory-106-installed`.
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260430T093329Z-bootimg-d6-pink-rm69260-panel-feature-inventory-106-installed.zip`
- Zip SHA-256: `12d437ab6247f3913497dcb1079e916dc0986a2f8b51bec1fbc1714a34ab40a6`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260430T093345Z`, `status=passed`, `gap_count=0`, `probe_fastboot_ok=True`, `restore_boot_ok=True`
- `bootimg-d6-clear-drm-rm69260-demura-backlight-crtc-hid-107` staged to Windows with probe SHA-256 `8a40f888f1c5e1682402e5a832ef36ed8380e71b4c30e8c8dafc61d178afa9f8` and passed as `bootimg-d6-pink-rm69260-demura-backlight-crtc-107-installed`.
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260430T092933Z-bootimg-d6-pink-rm69260-demura-backlight-crtc-107-installed.zip`
- Zip SHA-256: `0cd650ea8ad5ae256cbada3a0a2cdc1a9e7e54fda792cfad9211c2c65b4e47b9`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260430T092950Z`, `status=passed`, `gap_count=0`, `probe_fastboot_ok=True`, `restore_boot_ok=True`
- These runs extend Pink installed-mode coverage through the current Clear HID branch anchor, panel-feature inventory, and DEMURA/backlight/CRTC probe. They do not add Pink same-boot telemetry or a new physical panel observation.

2026-04-30 UTC installed-mode D6 `108` reset-CRTC safety result:

- `bootimg-d6-clear-drm-rm69260-panel-feature-reset-crtc-hid-108` staged to Windows with probe SHA-256 `30a6295f8867d27aa71329da95b8d44a74ce3895437a6b2a09a159f6c1d93c1d` and passed as `bootimg-d6-pink-rm69260-panel-feature-reset-crtc-108-installed`.
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260430T094618Z-bootimg-d6-pink-rm69260-panel-feature-reset-crtc-108-installed.zip`
- Zip SHA-256: `fc486644599ea9a2cfa8bfd33d0f95129a014f166edd2a99a9fabea36483474a`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260430T094634Z`, `status=passed`, `gap_count=0`, `probe_fastboot_ok=True`, `restore_boot_ok=True`
- This was a Pink installed-mode survivability check for the built reset-CRTC panel-feature image after Clear stopped enumerating on Mac USB. It does not provide payload telemetry, and `bootimg-d6-clear-drm-rm69260-panel-feature-real-hid-108` remains unrun on Pink.

2026-04-30 UTC installed-mode D6 `109`-`111` reset-panel-feature safety results:

- Intermediate `bootimg-d6-clear-drm-rm69260-panel-feature-reset-batch-crtc-hid-109` staged to Windows with probe SHA-256 `5e4447e439439571fdacb43c5b57aa1bd77eed17e06446cb781f4ce9fbf46094` and passed as `bootimg-d6-pink-rm69260-panel-feature-reset-batch-crtc-109-installed`.
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260430T095806Z-bootimg-d6-pink-rm69260-panel-feature-reset-batch-crtc-109-installed.zip`
- Zip SHA-256: `de69bec0c30f409c3525f5320cb0d49d675642df0657028d576628287a45c13c`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260430T095820Z`, `status=passed`, `gap_count=0`, `probe_fastboot_ok=True`, `restore_boot_ok=True`
- Current `bootimg-d6-clear-drm-rm69260-panel-feature-reset-batch-crtc-hid-110` staged to Windows with probe SHA-256 `c24b3089315198264f97f4db27da1fd0573a249d95b1c26b20b895c653c9b316` and passed as `bootimg-d6-pink-rm69260-panel-feature-reset-batch-crtc-110-installed`.
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260430T100601Z-bootimg-d6-pink-rm69260-panel-feature-reset-batch-crtc-110-installed.zip`
- Zip SHA-256: `6f775f27779281cf17d7d7c618ebc2bf128568b9e36d4fb198469bad8124544c`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260430T100613Z`, `status=passed`, `gap_count=0`, `probe_fastboot_ok=True`, `restore_boot_ok=True`
- `bootimg-d6-clear-drm-rm69260-panel-feature-reset-in-null-hid-111` staged to Windows with probe SHA-256 `d59f758b54a625a527d07dc87e54e5f87a50163f8d40c39a0e1b1fbdbff677a5` and passed as `bootimg-d6-pink-rm69260-panel-feature-reset-in-null-111-installed`.
- Copied-back zip: `roms-etc/nothing-windows-evidence-zips/20260430T101056Z-bootimg-d6-pink-rm69260-panel-feature-reset-in-null-111-installed.zip`
- Zip SHA-256: `c54a9e516bc05d17487c91818df3c148493fc71e9d937ea12576183601e5b683`
- Local review: `~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260430T101109Z`, `status=passed`, `gap_count=0`, `probe_fastboot_ok=True`, `restore_boot_ok=True`
- These runs extend Pink installed-mode survivability through the reset-batch and reset-in-null panel-feature variants. They still do not provide same-boot telemetry or a physical visibility claim, and `bootimg-d6-clear-drm-rm69260-panel-feature-real-hid-109` remains parked for a stronger same-boot lane rather than Pink installed-mode.

For the normal installed-mode bench session, prefer the wrapper so pre/post passive captures and export happen consistently:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run-nothing-phone-pink-windows-bench-session.ps1 `
  -RunInstalledBootDrill `
  -Label <prepared-probe-label> `
  -ProbeImage C:\path\to\boot.img `
  -ExpectedProbeSha256 <prepared-probe-boot-img-sha256>
```

After copying back both the passive capture and drill evidence, review the session locally:

```bash
./scripts/review-nothing-phone-pink-windows-bench.sh
```

The review writes to:

```text
~/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/<timestamp>/
```

It checks the bench role, the explicit non-attempt at same-boot control, observed device mode, stock restore image hashes, service-tool staging, and installed-mode restore evidence.

When reviewing with `--zip`, the reviewer extracts into the review output directory, records the zip SHA-256, tolerates an extra top-level folder, and copies `manifest.txt` plus `service-tool-dir-listing.txt` into the review output when they are present. It also uses the manifest's review mode to distinguish passive/no-drill evidence from installed `boot_a` validation evidence. For session zips, all bundled passive captures are validated.

If the Windows host and review host are not the same filesystem, export a passive/no-flash zip after capture:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\export-nothing-phone-pink-windows-bench-evidence.ps1 -NoDrill
```

To export an installed `boot_a` validation session, either pass the exact drill directory or omit `-NoDrill` to include the latest persistent `boot_a` drill:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\export-nothing-phone-pink-windows-bench-evidence.ps1 -DrillDir C:\path\to\drill-evidence
```

Exports include the latest passive capture and a service-tool directory listing by default. Raw `ReadBackFiles*` directories remain opt-in:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\export-nothing-phone-pink-windows-bench-evidence.ps1 -NoDrill -IncludeServiceLogs
powershell -ExecutionPolicy Bypass -File .\scripts\export-nothing-phone-pink-windows-bench-evidence.ps1 -NoDrill -IncludeServiceLogs -IncludeReadbacks
```

After copying a passive or no-flash session zip to the review host, review it directly. Zips produced with `-NoDrill` are auto-detected from the manifest:

```bash
./scripts/review-nothing-phone-pink-windows-bench.sh --zip /path/to/pink-windows-bench-evidence.zip
```

Use `--no-drill` only when reviewing older passive evidence that does not have a manifest.

For an installed `boot_a` validation session zip, include the drill review:

```bash
./scripts/review-nothing-phone-pink-windows-bench.sh --zip /path/to/pink-windows-bench-evidence.zip
```

If you extract the zip yourself, point the reviewer at the extracted root:

```bash
./scripts/review-nothing-phone-pink-windows-bench.sh --search-root /path/to/extracted/root
```

## EDL / Service-Tool Warmth

Do not force the phone into EDL just to prove the bench is warm. A normal readiness capture should be enough for routine sessions.

When the phone naturally enters Qualcomm `9008`, or when an explicitly planned read-only EDL pass is scheduled:

1. Close active ADB/fastboot trap loops.
2. Run the passive readiness capture first if possible.
3. Open `NothingFlashTool.exe` from `roms-etc\NothingPhoneUnbrickFiles\`.
4. Confirm the package presents as `Nothing Phone (25111Pro)`.
5. Run `Check Status`.
6. Preserve `SKU ROW`, `Ever Unlocked Yes`, COM port, and tool version evidence.
7. Prefer `ReadBack Logs` before any restore action.
8. Copy new `LogFiles*` and `ReadBackFiles*` directories back into the repo-local `roms-etc\NothingPhoneUnbrickFiles\` staging area.
9. Rerun the passive readiness capture after the phone returns to Android or fastboot.

For a real restore, follow [LLP 0113](../llp/0113-pink-nothing-phone-recovery-field-guide.guide.md). Keep `Flash Userdata` unchecked unless a wipe is the explicit decision.

## Decision Rules

- If the D6 lead lane can use Clear/macOS/temporary `fastboot boot`, keep Pink/Windows on recovery and installed-mode validation only.
- If Clear fails on display/input/rootfs and Pink becomes the likely D6 unit, rerun the evidence/control decision in LLP 0120 before investing in Windows same-boot control.
- If D6 must use installed `boot_a`, Pink/Windows may validate installed-mode execution and rollback. It still should not be credited with E1 same-boot control unless a separate Pink/Windows endpoint run proves it.
- If the phone is not visible through ADB, fastboot, or `9008`, stop and preserve host USB evidence before changing cables, ports, drivers, or keys.

## Evidence To Copy Back

For each Windows session, preserve:

- the passive readiness capture directory
- any persistent `boot_a` drill directory
- any `NothingFlashTool` `LogFiles*` and `ReadBackFiles*` directories created during the session
- the exact probe label, probe SHA-256, stock restore image path, stock restore SHA-256, host name, serial, active slot, and final device mode

Large images stay under `roms-etc/` or `~/expose-build`; do not commit them unless a later policy explicitly says otherwise.
