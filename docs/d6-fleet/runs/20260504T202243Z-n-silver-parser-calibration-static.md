# 20260504T202243Z N-SILVER Parser/Calibration Static Closure

Lane: `N-SILVER`
Device: Nothing Phone (4a) Pro Silver (`00339362A000940`)
Attention: unattended
Status: source/static plus retained-log review, no Silver phone run
Classification: display blocker refinement

## Purpose

Classify two remaining stock SDM names that looked adjacent to the selected
panel and color-calibration path: `SendPanelIdToParserManager()` and
`NotifyDisplayCalibrationMode(bool)`.

The question is whether either branch names a fresh RM69260 panel command, DRM
atomic payload, DSI packet, or lower frame-accounting side effect below the
already-closed demura, ABC/AIQE, QDCM/color-service, and secure/TVM metadata
families.

## Inputs

- `llp/0134-six-phone-d6-fleet-coordination.plan.md`
- `docs/d6-fleet/lanes/n-silver.md`
- `docs/d6-fleet/runs/20260504T010716Z-n-silver-sdm-demura-brightness-static.md`
- `docs/d6-fleet/runs/20260504T033059Z-n-silver-aiqe-abc-aidl-static.md`
- `docs/d6-fleet/runs/20260504T110449Z-n-silver-secure-tvm-vmfile-static.md`
- `docs/d6-fleet/runs/20260504T113217Z-n-silver-display-color-service-static.md`
- Stock vendor SDM core:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so`
- Retained stock/probe trees under:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state`,
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence`, and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-init-boot-drills`

No phone command was run. Silver remained unattended/source-only.

## Static Symbols

Relevant `libsdmcore.so` exports:

| Symbol | Address | Role |
| --- | ---: | --- |
| `sdm::DisplayBuiltIn::NotifyDisplayCalibrationMode(bool)` | `0x7c134` | Locks SDM state and forwards a boolean calibration-mode notification to ColorManager. |
| `sdm::DisplayBuiltIn::SetupCorrectionLayer()` | `0x8ab08` | Chooses the already-bounded ABC or demura correction-layer setup path. |
| `sdm::DisplayBuiltIn::SendPanelIdToParserManager()` | `0x8ddb0` | Packs the current panel id and sends it to a parser-manager/service interface. |
| `sdm::ColorManagerProxy::NotifyDisplayCalibrationMode(bool)` | `0xb204c` | Packs the calibration flag into a small ColorManager payload. |
| `sdm::DPUColorManager::NotifyDisplayCalibrationMode(bool)` | `0xb6cf0` | Fans the calibration-mode notification out to child color managers. |

Relevant strings are metadata and error strings:

```text
DisplayBuiltIn::%s: primary panel id value %lx
DisplayBuiltIn::%s: secondary panel id value %lx
DisplayBuiltIn::%s: panel id %lx
DisplayBuiltIn::%s: Failed to get panel id, error = %d
DisplayBuiltIn::%s: Failed to set the panel ids to the parser manager
NotifyDisplayCalibrationMode
SendPanelIdToParserManager
```

## Findings

`SendPanelIdToParserManager()` is a panel-id metadata sender. It requires the
parser-manager/service interface pointer at `this+0x4f60`, allocates a
24-byte generic payload, copies the current panel id value from `this+0x34b0`
into an 8-byte vector-style buffer, and dispatches the payload through the
interface virtual at offset `0x20` with operation id `0`. Failure logs are
`Failed to get panel id` or `Failed to set the panel ids to the parser manager`.

The only observed static caller in the reviewed window is
`SetupDemuraT0AndTn()`: it calls `SendPanelIdToParserManager()` before
`ValidateDemuraLicense()`, `SetupDemuraT0()`, `GetDemuraTnUserCtrl()`, and
`SetupDemuraTn()`. That places the branch inside demura/parser configuration,
not below KMS/DRM/DSI scanout.

`NotifyDisplayCalibrationMode(bool)` is a ColorManager notification. The
`DisplayBuiltIn` wrapper waits for pending commit state to clear, checks the
ColorManager proxy at `this+0x6a8`, and calls its
`NotifyDisplayCalibrationMode(bool)` method. `ColorManagerProxy` then packs the
boolean into a small payload and calls its internal color-manager service
interface. `DPUColorManager` fans the same boolean out to each child color
manager. None of these paths writes a connector, CRTC, plane, DSI command, or
panel-feature object directly.

`SetupCorrectionLayer()` confirms the same boundary: it only selects
`SetupABCLayer()` or `SetupDemuraLayer()` depending on an internal ABC flag.
Those correction-layer families are already closed for Silver unless a later
inventory proves a concrete enabled interface plus payload below the accepted
first-frame 120 KMS/DSI/vblank path.

## Retained Evidence Check

Exact retained searches for `SendPanelIdToParserManager` and
`NotifyDisplayCalibrationMode` found no stock/probe log evidence naming either
path as a selected-RM display-start payload. Targeted searches for
`Failed to set the panel ids`, `Failed to get panel id`, `ABC panel id`,
`DisplayCalibration`, `calibration mode`, and `parser manager` also found no
retained actionable hit.

Older retained panel-id reads, such as `primary_default_panel` value
`000005db`, are selector/inventory evidence. They do not name a generated
parser-manager payload that changes lower frame accounting or visible text.

## Decision

Close Silver phone runs whose only new variable is
`SendPanelIdToParserManager()`, `NotifyDisplayCalibrationMode(bool)`,
`ColorManagerProxy::NotifyDisplayCalibrationMode(bool)`, or
`DPUColorManager::NotifyDisplayCalibrationMode(bool)`.

These paths reduce to panel-id metadata export, demura/parser setup ordering,
and ColorManager calibration-mode notification. They do not name a generated
RM69260 command, DRM atomic payload, DSI packet, KMS state tuple, or lower
frame-accounting latch.

Reopen only if source or retained stock evidence names a concrete parser output
or calibration-mode callback that writes a selected-RM payload or changes
`num_bl_frames`, panel brightness, command-DMA line/frame progress, sustained
FPS/frame count, or visible text.

## Next

N-SILVER remains source-only. Do not spend controlled Silver transport on
panel-id parser-manager or display-calibration notification names alone.
