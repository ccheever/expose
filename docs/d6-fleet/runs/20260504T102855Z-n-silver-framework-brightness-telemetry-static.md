# 20260504T102855Z N-SILVER Framework Brightness Telemetry Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/log review only
Classification: display blocker refinement / no phone run

## Purpose

Classify the remaining Nothing/Android framework brightness telemetry before
treating `NtDisplayBrightnessController`, `NothSensorHelper`,
`debug.tracing.screen_brightness`, GCP, or IdleFPS names as a new Silver
display-start branch.

No phone command was run. N-SILVER remained source-only.

## Inputs

- Stock display oracle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle/20260430T123139Z-clear-stock-sf-sdm-oracle/`
- Stock Android state snapshots under:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/`
- Stock hub Android state:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-hub-state/20260501T083558Z-clear-android-hub/`
- Existing display/backlight closure:
  `docs/d6-fleet/runs/20260504T030212Z-n-silver-displayconfig-backlight-static.md`

Useful reducers:

```sh
awk '{tag=$6; sub(":$","",tag); count[tag]++} END {for (t in count) print count[t], t}' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle/20260430T123139Z-clear-stock-sf-sdm-oracle/display-log-filtered.txt \
  | sort -nr | head -80

rg --no-filename 'debug.tracing.screen_brightness|notifyBrightness 70001 backlight@|NtDisplayBrightnessController: mSupport|mSupportGCPFeature|mSupportIdlefpsFeature|mBrightnessExtensionSupport' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-hub-state \
  | sed -E 's/^.*(debug\.tracing\.screen_brightness:)[0-9.]+/\1<value>/; s/^.*(notifyBrightness 70001 backlight@)[0-9]+/\1<value>/; s/^.*(NtDisplayBrightnessController: .*)/\1/' \
  | sort | uniq -c | sort -nr | head -120
```

## Findings

The reduced visible-stock display log is dominated by already-closed SDM
bookkeeping plus framework brightness observers. After SDM, the largest
remaining display-relevant tags are `healthd`, `HealthLoop`,
`NothSensorHelper`, `BrightnessSynchronizer`, `DisplayPowerController[0]`, and
`DisplayDeviceRepository`. The stock oracle contains 98 `HealthLoop` and 47
`NothSensorHelper` lines in its display-filtered log.

`NtDisplayBrightnessController` initializes with:

- `mSupportLtpoFeature=false`
- `mSupportGCPFeature=true`
- `mSupportIdlefpsFeature=true`
- `mBrightnessExtensionSupport=false`
- `mSupportSdrHdrMixCompose=true`

The same log block prints HBM lux thresholds, normalized HBM backlight floats,
and thermal-limit floats. Across stock-state captures this exact feature line
appears repeatedly, but `rg` finds no corresponding GCP, IdleFPS, or Sdr/HDR
mix-composition payload in the extracted stock display config or vendor display
libraries. The values match Android brightness policy and feature gating, not a
DRM connector, CRTC, DSI, or RM69260 panel payload.

`NothSensorHelper` is also observer/telemetry-side in the retained logs. In the
latest stock state, the first `notifyBrightness 70001 backlight@5625` follows:

- ambient-light HAL delivery from `sensors-hal`;
- `SensorExtensionImpl-AIDL: execSyncIntInt ...`;
- `AutomaticBrightnessController: First lux ...`;
- `DisplayBrightnessStrategySelector` switching to
  `AutomaticBrightnessStrategy`;
- `DisplayPowerController[0]` recording a normalized `BrightnessEvent`.

Retained stock searches reduce to 276 `notifyBrightness 70001 backlight@<value>`
lines. They do not name a kernel property write, DRM atomic payload, SDM
`SetPanelBrightness()` call, DCS packet, or selected-RM connector/CRTC/plane id.

`HealthLoop` and `healthd` likewise mirror a debug property rather than provide
a display-start primitive. Retained stock logs show 203
`debug.tracing.screen_brightness:<value>` lines, and stock `getprop` files show
matching `debug.nt.screen_brightness` and `debug.tracing.screen_brightness`
values. The hub stock capture reports values such as `3.155924` and later
`0.500000`, including lines where `lcd_off=1`, so this signal is health/thermal
telemetry rather than a normalized backlight command or panel-on proof.

## Decision

Close N-SILVER branches whose only new variable is mimicking
`NtDisplayBrightnessController` feature flags (`GCP`, `IdleFPS`, SDR/HDR mix
compose), `NothSensorHelper notifyBrightness 70001`, `debug.nt.screen_brightness`,
`debug.tracing.screen_brightness`, `HealthLoop`, `BrightnessSynchronizer`, or
framework `DisplayPowerController` brightness events.

The existing lower-level evidence is stronger: Clear/Silver runs already wrote
connector brightness, sysfs panel backlight, DCS brightness, `sv_bl_scale`,
`dimming_dyn_ctrl`, and related SDM/DPPS brightness branches while the relevant
lower signals stayed dark or transient. Framework telemetry does not reopen
those paths.

## Reopen Criteria

Reopen only if source or stock logs name a concrete generated payload below this
framework layer: a selected-RM DRM property/value, SDM `SetPanelBrightness()`
payload, DSI/DCS command, SDE backlight callback, or panel/video accounting side
effect that differs from the already-tested brightness, dimming, DPPS, and
DisplayConfig branches.

## Next

N-SILVER remains source-only. Continue looking for named lower frame-accounting,
panel-backlight, command-DMA, or RM69260 video side effects below the accepted
KMS/DSI/vblank path.
