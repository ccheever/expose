# 20260504T104328Z N-SILVER Panel Boot Params Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/static and retained-log review only
Classification: display blocker refinement / no phone run

## Purpose

Classify the stock `SendPanelBootParams` / `GetPanelBootParamString` branch
found in Qualcomm SDM vendor libraries. This pass asks whether the "panel boot
params" wording names a new selected-RM display-start payload worth spending
Silver transport on.

No phone, `adb`, `fastboot`, build-machine USB, or board-claim action was run.

## Inputs

- Stock display DAL library:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmdal.so`
  SHA-256 `52c505ba12e380c9d66d949c0bd60a6f088b3cfff82b1a23b13da97095c7bdd3`
- Stock SDM core library:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so`
  SHA-256 `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`
- Debug symbol sidecars:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/analysis-debugdata/libsdmdal.so.debugelf.nm.txt`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/analysis-debugdata/libsdmcore.so.debugelf.nm.txt`
- Retained stock/probe evidence under:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/`
- Prior Silver run log:
  `docs/nothing-phone-4a-pro-silver-rm69260-acm-run-log.md`

Useful reducers:

```sh
nm -D -C /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmdal.so \
  | rg 'GetPanelBootParamString|HWInfoDRM'

nm -D -C /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so \
  | rg 'SendPanelBootParams|GetPanelBootParamString|CoreIPCVmCallbackImpl'

objdump -d --demangle --symbolize-operands \
  --start-address=0x1deb4 --stop-address=0x1e528 \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmdal.so

objdump -d --demangle --symbolize-operands \
  --start-address=0x49520 --stop-address=0x49758 \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so

rg -n 'msm_drm\.dsi_display0|dsi_display0|Panel Boot param string|SendPanelBootParams' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence
```

## Findings

`libsdmdal.so` exports
`sdm::HWInfoDRM::GetPanelBootParamString(std::__1::basic_string<char>*)` at
`0x1deb4`. Its disassembly does not build a panel command, DRM property, or DCS
payload. It clears the output string, creates the base path
`/sys/module/msm_drm/parameters/`, then loops over `dsi_display%d` names
starting at `0`. For each openable parameter, it reads up to 1024 bytes, strips
line-feed and carriage-return characters, and appends
`dsi_displayN=<parameter-value>` to the output string. When the iterator ends,
the only stock-side log string is:
`HWInfoDRM::%s: Panel Boot param string %s`.

`libsdmcore.so` exports
`sdm::CoreIPCVmCallbackImpl::SendPanelBootParams()` at `0x49520`.
That function allocates an `IPCPanelBootParams` payload, calls the HW-info
provider above, and sends it through the generic IPC interface with operation
`4`. Its failures log only `Failed to Send SendPanelBootParams` or
`Failed to set panel boot params, error = %d`. This is VM/core metadata
distribution for the already-selected panel boot parameter, not a local
display-start primitive.

The retained stock and probe evidence confirms the value is already the known
RM69260 selector:

- Stock logs repeatedly carry
  `msm_drm.dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`
  in kernel bootargs.
- The kernel then probes and binds
  `qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`.
- Prior Expose payloads already read
  `/sys/module/msm_drm/parameters/dsi_display0` and retained
  `qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`.
- The Silver RM69260 run log records the corrected module-option parser:
  `/proc/cmdline` carried the same `msm_drm.dsi_display0=...` value, the sysfs
  parameter read back the selector, `/dev/dri/card0` existed, and the RM debugfs
  directory was present.

No retained stock log shows `Panel Boot param string` or
`SendPanelBootParams` as an error or lower-frame-accounting event. The path is
therefore a way for SDM VM IPC to publish the already-known kernel module
selection string. It does not add a new selected-RM packet sequence, connector
property, CRTC/plane payload, bridge callback, DSI timing side effect, or frame
accounting latch beyond the already-closed selected-DT, mode-transition, and
RM69260 module-option evidence.

## Decision

Do not queue a Silver probe for panel boot params, `SendPanelBootParams`,
`IPCPanelBootParams`, or another `/sys/module/msm_drm/parameters/dsi_display0`
readback. The stock payload is the same selector that stage0 already sets and
retains:
`qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`.

Reopen only if source or stock logs show IPC op `4` driving a concrete
selected-RM display side effect in the current non-VM boot path, or if a future
retained run shows the RM selector differs from the known
`dsi_display0` value.

## Next

N-SILVER remains source-only. The next useful work is still source/log review
for a concrete selected-RM payload or a board-claimed serial-pinned passive
inventory only if transport freshness becomes necessary.
