# 20260504T113217Z N-SILVER Display Color Service Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained-log review
Classification: display blocker refinement; no phone run

## Purpose

Classify Qualcomm's `vendor.qti.hardware.display.color-service`, its
`IDisplayColor` / `IDisplayPostproc` binder surface, the QDCM app dependency
noise, and the exposed SPR/render-intent hooks before treating them as possible
Silver display-start shortcuts.

No phone, `adb`, `fastboot`, build-machine USB, board claim, or physical
operator action was used. The operator is unavailable, so this pass is limited
to retained evidence and vendor-binary static decode.

## Inputs

- LLP 0134 fleet plan and current N-SILVER lane notes.
- Vendor display color service:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/bin/hw/vendor.qti.hardware.display.color-service`
  SHA-256 `6042d669b0d03bef0bbd02885f1ae7c95936c7ad9dadc7220d63b19f9d7ab9cc`
- Vendor SDM client library:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmclient.so`
  SHA-256 `3d92366b6bdca259a7f0df52c82b830f37ed9b7a10d8064bff6aada945004949`
- Vendor SDM core library:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so`
  SHA-256 `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`
- Silver stock no-hub oracle listing:
  `/Users/ccheever/expose-build/oracle-bundles/silver-stock-nohub-20260501T201311Z/`
- Clear visible-stock display oracle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle/20260430T035523Z-clear-stock-display-on-oracle-087/`
- Prior N-SILVER closures:
  `20260504T024831Z-n-silver-qdcm-color-assets-static.md`,
  `20260504T033059Z-n-silver-aiqe-abc-aidl-static.md`,
  `20260504T103516Z-n-silver-live-drm-residual-property-static.md`,
  `20260504T111140Z-n-silver-cac-stc-noise-static.md`, and
  `20260504T112424Z-n-silver-gralloc-qos-composer-static.md`.

## Commands

Useful reducers:

```sh
strings -a vendor.qti.hardware.display.color-service |
  rg -n 'disp_api_|DisplayColor|DisplayPostproc|qdcm_socket|spr mode|render intent|vendor.display.qdcm_socket_service'

objdump -T vendor.qti.hardware.display.color-service |
  c++filt |
  rg -i 'Display|Color|Postproc|spr|render|vndapi|AIDL|BnDisplay|IDisplay'

objdump -p vendor.qti.hardware.display.color-service |
  sed -n '/Dynamic Section:/,/Version References:/p'

rg -n \
  'vendor\.qti\.hardware\.display\.color-service|vendor\.display\.color\.V1_0\.IDisplayColor|qdcm_ff|IDisplayColor service|DisplayColor|DisplayPostproc|qdcm_socket' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro \
  /Users/ccheever/expose-build/oracle-bundles/silver-stock-nohub-20260501T201311Z
```

## Static Findings

The color service binary is a small binder/socket front end. Its dynamic
dependencies name:

- `vendor.qti.hardware.display.color-V1-ndk.so`
- `vendor.qti.hardware.display.postproc-V1-ndk.so`
- `libsdm-disp-vndapis.so`
- Android binder/base/log/runtime libraries.

Its imported display API functions are narrow:

| Surface | Static role |
| --- | --- |
| `disp_api_init()` / `disp_api_deinit()` | Service lifecycle into the vendor display API library. |
| `disp_api_get_num_render_intents()` / `disp_api_get_render_intents()` | Color render-intent enumeration for clients. |
| `disp_api_get_spr_mode()` / `disp_api_set_spr_mode()` | SPR mode get/set exposed through `IDisplayPostproc`. |
| `vendor.display.qdcm_socket_service` local socket | Legacy QDCM/postproc socket bridge for client requests. |
| `IDisplayColor` / `IDisplayPostproc` | AIDL service descriptors and lazy binder registration. |

The binary strings include `DisplayColor`, `DisplayPostproc`, render-intent
errors, SPR-mode errors, and the QDCM socket property, but they do not name a
selected RM69260 connector/CRTC/plane tuple, DSI command, command-DMA latch,
panel brightness side effect, or frame-accounting callback.

This is adjacent to the QDCM color-asset and CAC/STC/noise closures, not below
them. The earlier QDCM asset review found concrete color calibration data, but
SDM routes those assets through color-mode and Snapdragon Color Manager payload
generation. This service does not add the missing generated PPFeature payload;
it only exposes client-facing render-intent and SPR-mode controls.

## Retained Evidence Search

Retained stock evidence confirms the service file and binary are present, but
the visible-stock path also repeatedly reports that the legacy QDCM package's
shared-library dependency is unavailable:

- Silver stock no-hub oracle lists
  `/vendor/etc/init/vendor.qti.hardware.display.color-service.rc` and
  `vendor.qti.hardware.display.color-service`.
- Silver post-restore stock logcat:
  `Package com.qti.snapdragon.qdcm_ff requires unavailable shared library vendor.display.color.V1_0.IDisplayColor; failing!`
- Clear visible-stock display oracle logs the same QDCM package failure while
  the display is already visibly working.
- The Clear oracle also reports only ordinary package-manager/storage-manager
  QDCM app handling, not a selected-RM physical-display payload.

That makes the QDCM app dependency error a stock Android noise line, not a
reason to run a Silver display probe. If visible stock Android can carry that
failure, then reproducing the legacy QDCM app/library state is not sufficient
to explain the Expose first-frame 120 path's missing lower proof.

## Decision

Close `vendor.qti.hardware.display.color-service`, `IDisplayColor`,
`IDisplayPostproc`, QDCM socket-service names, render-intent enumeration, and
SPR-mode get/set as immediate Silver display probes.

This does not close a future color payload generated by SDM/Snapdragon Color
Manager. It closes source-free guesses such as "start the color service",
"fix QDCM app library registration", "query render intents", or "toggle SPR
mode" without a concrete selected-RM payload. Existing Silver and Clear
evidence already crosses KMS latch, DSI kickoff/wait, vblank/event delivery,
color/PP capability inventory, QDCM asset classification, and CAC/STC/noise
classification. The missing proof remains lower: sustained FPS/frame count,
`num_bl_frames`, command-DMA frame fields, panel brightness, or visible text.

Reopen this family only if future source or stock evidence names a concrete
generated PPFeature, SPR, render-intent, or postproc payload tied to a lower
proof signal on the selected RM69260 path.

## Next

N-SILVER stays source-only while the operator is unavailable. Do not build a
phone run from color-service, QDCM app, render-intent, or SPR-mode names alone.
If Silver transport freshness becomes necessary, do only a serial-pinned
passive inventory after the board claim and handoff.
