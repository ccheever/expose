# 20260504T105600Z N-SILVER Event-Proxy Analytics Static Closure

Lane: `N-SILVER`
Device: Nothing Phone (4a) Pro Silver (`00339362A000940`)
Attention: unattended
Status: source/static plus retained-log review, no Silver phone run
Classification: display blocker refinement

## Purpose

Close the residual Qualcomm SDM event-proxy family as a Silver display-start
shortcut. The tempting symbols are `PanelOprInfo`, `PanelBacklightInfo`,
`SetPaHistCollection`, `GetPaHistBins`, `EnableCopr`, and `GetCoprStats`.
This pass asks whether they hide a stage0-safe RM69260 command, DRM atomic
payload, or lower frame-accounting latch below the already-proven
KMS/DSI/vblank path.

## Inputs

- `llp/0134-six-phone-d6-fleet-coordination.plan.md`
- `docs/d6-fleet/lanes/n-silver.md`
- `docs/d6-fleet/runs/20260504T084755Z-n-silver-hwevents-displayevent-static.md`
- Stock vendor display libraries:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmextension.so`
- Retained stock/probe trees under:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state`,
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence`, and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-init-boot-drills`

No phone command was run. The user reported they were going to sleep, so this
lane stayed strictly unattended/source-only.

## Static Findings

`libsdmcore.so` exports the SDM entry points as thin event-proxy wrappers:

```text
000000000007d900 0000000000000010 T sdm::DisplayBuiltIn::PanelOprInfo(...)
000000000007d910 0000000000000010 T sdm::DisplayBuiltIn::SetPaHistCollection(...)
000000000007d920 0000000000000010 T sdm::DisplayBuiltIn::GetPaHistBins(...)
000000000007dd74 0000000000000010 T sdm::DisplayBuiltIn::PanelBacklightInfo(...)
000000000007ef50 0000000000000188 T sdm::DisplayBuiltIn::EnableCopr(bool)
000000000007f0d8 000000000000012c T sdm::DisplayBuiltIn::GetCoprStats(...)
```

The four 16-byte wrappers only add the `EventProxyInfo` member offset
`0x4ea0` and branch to `EventProxyInfo`; they do not call the DRM/DAL/KMS
paths directly.

`EventProxyInfo::Init()` dynamically resolves `GetDispEventProxyFactIntf` from
`libsdmextension.so`, asks that factory for a proxy, and initializes the
created interface. The failure strings around the function are interface-load
strings such as `Fail to retrieve GetDispEventProxyFactIntf`, not panel-start
or selected-RM command strings.

The `EventProxyInfo` methods then allocate a `GenericPayload` and dispatch
small proxy operation ids:

| Core method | Payload shape | Proxy op |
| --- | --- | --- |
| `PanelOprInfo(...)` | panel name, enable flag, callback pointer | `0` |
| `SetPaHistCollection(...)` | panel name, enable flag, callback pointer | `1` |
| `PanelBacklightInfo(...)` | panel name, enable flag, callback pointer | `2` |
| `EnableCopr(...)` | panel name, enable flag, callback pointer | `3` |
| `GetPaHistBins(...)` | bins output pointer | `4` |

`libsdmextension.so` confirms those names are observer/readback plumbing, not a
KMS commit path. Relevant exports include:

```text
000000000021c6e8 00000000000003e8 T sdm::DisplayEventProxyIntfImpl::SetPanelOprInfoEnable(...)
000000000021cad0 00000000000008bc T sdm::DisplayEventProxyIntfImpl::SetPaHistCollection(...)
000000000021d38c 00000000000003e8 T sdm::DisplayEventProxyIntfImpl::SetPanelBLInfoEnable(...)
000000000021d774 0000000000000540 T sdm::DisplayEventProxyIntfImpl::EnableCoprStats(...)
000000000021dcb4 0000000000000200 T sdm::DisplayEventProxyIntfImpl::GetPaHistBins(...)
000000000021deb4 0000000000000160 T sdm::DisplayEventProxyIntfImpl::NotifyOprEvent(...)
000000000021e014 00000000000001a4 T sdm::DisplayEventProxyIntfImpl::NotifyBacklightEvent(...)
000000000021e1b8 0000000000000138 T sdm::DisplayEventProxyIntfImpl::NotifyCoprEvent(...)
```

The concrete backlight, OPR, PA-histogram, and COPR implementations validate
payload size and panel name, register or deregister observers, store callback
pointers, read PA histogram bins, and notify callbacks. The adjacent strings
are likewise event/analytics strings: `OPR event received`,
`Copr Stats event received`, `Set PA hist irq`, `Set PA hist enable`,
`Panel Brightness`, and `Failed to read Sysfs panel brightness`.

The exported `DisplayEventProxyIntfImpl::ProcessOps()` symbol itself is only a
stub returning `-95` (`EOPNOTSUPP`). That makes this family even less useful as
a direct replay target: the useful code paths are the concrete event-enable,
notification, and readback methods, not a hidden DRM property writer.

## Retained Evidence Check

Targeted retained-log searches for:

```text
PanelOprInfo
DisplayBacklightEvent
DispEventState
DisplayEventProxy
OPR Event
BackLight Event
Copr Stats
CoprStatus
PaHist
SetPanelOprInfoEnable
SetPanelBLInfoEnable
vendor.display.enable_hist_intr
vendor.display.enable_demura_backlight_screen_refresh
```

returned no stock/probe evidence naming this as a selected-RM display-start
payload.

The adjacent event-registration family is already bounded by
`20260504T084755Z-n-silver-hwevents-displayevent-static.md`: Silver `071`,
Clear `136`, and Clear `140` proved CRTC event files, generic
`DRM_EVENT_VBLANK`, COPR/status event registration, and SDM DisplayEvent /
`frame_done` registration can all work while the lower proof remains absent:
`num_bl_frames=0`, measured FPS/frame count returns to zero, no exact
`frame_done`/`retire`/`vsync` trace hits, and no visible text proof.

## Decision

Close Silver phone runs whose only new variable is mimicking or registering
`PanelOprInfo`, `PanelBacklightInfo`, PA histogram collection/readback, COPR
stats enable/readback, or the associated event-proxy callbacks.

These paths are analytics/observer/readback surfaces. They do not name a
generated RM69260 panel command, DRM atomic payload, KMS state tuple, or lower
frame-accounting latch beyond the already-accepted event registrations and
generic vblank delivery.

Reopen only if source or retained stock evidence names a concrete callback
payload or post-event side effect that is different from the already-tested
event registrations and is tied to `num_bl_frames`, panel brightness, command
DMA frame progress, or visible text.

## Next

N-SILVER remains source-only. The next useful work still needs a named
stock-generated payload or selected-RM side effect below accepted KMS, DSI
kickoff, CRTC frame-event work, and generic vblank delivery.
