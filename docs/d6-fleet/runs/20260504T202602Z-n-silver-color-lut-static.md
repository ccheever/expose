# 20260504T202602Z N-SILVER Color LUT Static Closure

Lane: `N-SILVER`
Device: Nothing Phone (4a) Pro Silver (`00339362A000940`)
Attention: unattended
Status: source/static plus retained-log review, no Silver phone run
Classification: display blocker refinement

## Purpose

Classify the exact `ClearLUTs()` and QDCM mode-status notification names that
remain adjacent to stock color-mode setup. This pass asks whether those names
hide a replayable selected-RM payload below the already-closed QDCM asset,
ColorManager, DSPP/LTM/color, and parser/calibration branches.

## Inputs

- `llp/0134-six-phone-d6-fleet-coordination.plan.md`
- `docs/d6-fleet/lanes/n-silver.md`
- `docs/d6-fleet/runs/20260504T023757Z-n-silver-dspp-ltm-color-static.md`
- `docs/d6-fleet/runs/20260504T024831Z-n-silver-qdcm-color-assets-static.md`
- `docs/d6-fleet/runs/20260504T113217Z-n-silver-display-color-service-static.md`
- `docs/d6-fleet/runs/20260504T202243Z-n-silver-parser-calibration-static.md`
- Stock vendor SDM core:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so`
- Retained stock/probe trees under:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state`,
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence`, and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-init-boot-drills`

No phone command was run.

## Static Symbols

Relevant `libsdmcore.so` exports:

| Symbol | Address | Role |
| --- | ---: | --- |
| `sdm::DisplayBuiltIn::ClearLUTs()` | `0x7c014` | Waits for commit state, clears SDM color/LUT state, and calls display/color bookkeeping. |
| `sdm::DisplayBase::SetColorMode(...)` | `0x55a2c` | Color-mode selection and ColorManager routing. |
| `sdm::DisplayBase::SetColorModeById(int)` | `0x56444` | Id-to-mode wrapper. |
| `sdm::DisplayBase::SetColorModeInternal(...)` | `0x71ff0` | Internal color-mode apply path. |
| `sdm::ColorManagerProxy::Commit()` | `0xb0f28` | Flushes queued PP features through the color hook. |
| `sdm::ColorManagerProxy::UpdateModeHwassets(...)` | `0xb3294` | Converts QDCM mode assets into queued PP features, already bounded. |

Relevant strings:

```text
DisplayBuiltIn::%s: Failed to notify QDCM Mode status, ret = %d state = %d
DisplayBase::%s: Color Mode = %s
DisplayBase::%s: Color Mode Name = %s corresponding mode_id = %d
DisplayBase::%s: Number of Color Modes = %d
ColorManager::%s: Failed to convert hw assets to PP features, error = %d
ColorManager::%s: Setting PPFeatures for core_id=%d
```

## Findings

`ClearLUTs()` is not a hidden panel or DRM writer. It locks the SDM display and
commit mutexes, waits for any pending commit state to clear, resets a local
color/LUT dirty byte at `this+0x85b`, and then calls through existing
display/color bookkeeping under the CompManager/display lock. It does not
construct a connector, CRTC, plane, DSI, panel-feature, or DPPS payload by
itself.

The adjacent QDCM mode-status failure string is part of ColorManager status
notification, not a selected-RM command path. The implementation surface around
it is the already-bounded color-mode family: `SetColorMode*()` selects modes,
`ColorManagerProxy::UpdateModeHwassets()` asks Snapdragon Color Manager to
convert QDCM assets into PP features, and `ColorManagerProxy::Commit()` flushes
queued PP features through the lower color hook. Prior N-SILVER closures already
record that RM69260 QDCM JSON assets are not raw DRM blobs and that no concrete
stock-generated PP payload has been named for the first-frame 120 blocker.

## Retained Evidence Check

Exact retained searches for `ClearLUTs` found no stock/probe log evidence.
Targeted retained searches for `Failed to notify QDCM Mode status`,
`QDCM Mode`, `clear LUT`, `ColorMgrSetMode`, `SetColorMode`, and stock color
mode strings found no actionable selected-RM display-start payload.

The absence of a retained hit is consistent with the existing stock oracle:
stock Android can report color modes and QDCM app/service state while the D6
first-frame blocker remains below framework color selection.

## Decision

Close Silver phone runs whose only new variable is `ClearLUTs()`, QDCM
mode-status notification, or direct repetition of `SetColorMode*()` names.

These paths are color-mode/LUT bookkeeping and ColorManager PP-feature
plumbing. They do not name a generated RM69260 command, DRM atomic payload,
DSI packet, KMS state tuple, or lower frame-accounting latch.

Reopen only if source or retained stock evidence names a concrete generated
PPFeature/LUT payload for the selected RM69260 path and ties it to
`num_bl_frames`, panel brightness, command-DMA line/frame progress, sustained
FPS/frame count, or visible text.

## Next

N-SILVER remains source-only. Do not spend controlled Silver transport on color
LUT clear or QDCM mode-status names alone.
