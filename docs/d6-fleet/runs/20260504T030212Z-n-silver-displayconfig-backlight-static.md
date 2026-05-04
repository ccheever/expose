# 20260504T030212Z N-SILVER DisplayConfig Backlight Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: complete
Classification: source/static only; no phone command

## Purpose

Classify stock Android display configuration and backlight calibration files
before treating framework brightness, HBM, or panel backlight XML as a fresh
Silver display-start payload.

This pass is separate from the `sv_bl_scale=65535` capsule. It asks whether
stock config files contain a simpler RM69260 kernel-facing brightness or
panel-start asset that should supersede the current `151` run.

## Inputs

- Stock display config root:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-display-config-20260429`
- Active display config XML:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-display-config-20260429/displayconfig/display_id_4630947050240568210.xml`
- Active display config XML SHA-256:
  `b80fd39539afad7aeb05c979032c8b31bb294ae850922500b1fd3095af42e8d7`
- RM69260 QDCM JSON SHA-256, for comparison:
  `8d8c52f50dd5c348f83e91cf149e1242e6fa9ea6b7c6045d17b35be65e9c4eb8`
- Stock/retained logs:
  - `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T014938Z-post-d6-clear-drm-rm69260-aiqe-inventory-rmclosure-acm-154-nowrap/logcat-all.txt`
  - `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260501T180517Z-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-177-hidmon/logcat-all.txt`
  - `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T021343Z-d6-clear-drm-rm69260-mode120-expected-early-repaint-acm-155-nowrap-orchestrator/host-serial-console/serial-read.txt`

## Findings

Stock Android maps the built-in RM69260 display to
`local:4630947050240568210`. The matching XML is a framework
`DisplayDeviceConfig` brightness policy file, not a raw panel command asset:

- It contains a 17-point float brightness-to-nits map from `0.0 -> 2.0 nits`
  through `1.0 -> 2700.0 nits`.
- Its HBM section is policy data: enabled, transition point `0.6`, minimum lux
  `7500.0`, 1800 second window, 300 second maximum, 60 second minimum, and SDR/HDR
  ratio points.
- It does not name RM69260, DRM properties, DCS bytes, DPPS features, SDE
  panel-feature ids, or kernel command payloads.

The stock `display/` directory has RM69260 QDCM color JSON files, but it does
not have an RM69260 or RM692J0 `backlight_calib_*.xml`. The backlight
calibration XML files present are for Sharp, NT37801, R66451, and VTDR6130
panels, not the active RM69260 BOE video node.

Stock Android logs confirm that this framework layer talks in normalized
brightness and policy terms. Examples from retained logs include:

- `BrightnessEvent` entries for `Built-in Screen(local:4630947050240568210)`
  with normalized brightness around `0.31..0.34`, nits around `88..109`, and
  HBM mode off.
- `BrightnessSynchronizer` mapping those float values to framework integer
  brightness values around `79..82`.
- `NothSensorHelper` entries reporting `notifyBrightness` with
  `backlight@5257..5625`.

Those are useful stock Android policy observations, but they are not the
missing lower-level Expose payload. Clear run `155` already drove the lower
surfaces harder than this framework policy suggests: it wrote connector
`brightness=16383`, set `/sys/class/backlight/panel0-backlight/brightness` to
`16383`, and repeatedly retained `actual_brightness=0`. The same run briefly
reported `fps: 1.9 frame_count:2`, then returned to `fps: 0.0 frame_count:0`
post-close, with userspace `VSYNC=0` and command-DMA frame fields still absent.

## Interpretation

Do not build a Silver payload that copies
`display_id_4630947050240568210.xml`, HBM policy thresholds, framework
brightness floats, or missing RM69260 backlight-calibration XML into a direct
kernel write. The stock XML is Android display-policy input above HWC/SDM, not
a panel-start primitive below the already-proven KMS/DSI/vblank/CRTC-frame-event
path.

This also closes "try HBM/displayconfig/backlight calibration" as an unattended
Silver shortcut. A future backlight-side payload still needs a named
kernel-facing side effect from SDM/DAL/MSM source or live stock traces; framework
brightness policy alone is not enough.

## Result

DisplayConfig/HBM/backlight-calibration is closed as an immediate Silver build
target. Keep `bootimg-d6-silver-drm-rm69260-mode120-svblscale-acm-151` as the
next source-backed Silver phone slot after board claim, operator presence, and
transport recovery/confirmation.
