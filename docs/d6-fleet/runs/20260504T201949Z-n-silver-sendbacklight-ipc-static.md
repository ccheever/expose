# 20260504T201949Z N-SILVER SendBacklight IPC Static Closure

Lane: `N-SILVER`
Device: Nothing Phone (4a) Pro Silver (`00339362A000940`)
Attention: unattended
Status: source/static plus disassembly review, no Silver phone run
Classification: display blocker refinement

## Purpose

Classify the adjacent stock SDM backlight-event branch before treating
`SendBacklight()`, `HandleBacklightEvent()`, `IPCBacklightParams`, or
`DisplayBacklightEvent` as a fresh Silver phone-run variable.

This pass asks whether the branch writes a lower RM69260 panel, DRM, DSI, or
frame-accounting side effect that is different from the already-closed
brightness, DisplayConfig, event-proxy, demura, and VM-service surfaces.

## Inputs

- `llp/0134-six-phone-d6-fleet-coordination.plan.md`
- `docs/d6-fleet/lanes/n-silver.md`
- `docs/d6-fleet/runs/20260504T010716Z-n-silver-sdm-demura-brightness-static.md`
- `docs/d6-fleet/runs/20260504T030212Z-n-silver-displayconfig-backlight-static.md`
- `docs/d6-fleet/runs/20260504T105600Z-n-silver-event-proxy-analytics-static.md`
- Stock vendor SDM core:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/vendor-display-extract-20260429T2227Z/lib64/libsdmcore.so`

No phone command was run. The operator is unavailable and P-GREEN owns the
shared attended resources, so Silver stayed source-only.

## Static Symbols

Relevant `libsdmcore.so` exports:

| Symbol | Address | Role |
| --- | ---: | --- |
| `sdm::DisplayBuiltIn::SetPanelBrightness(float, bool)` | `0x78448` | Normalized brightness setter, already covered by brightness/demura closures. |
| `sdm::DisplayBuiltIn::GetPanelBrightness(float*)` | `0x787f4` | Readback wrapper. |
| `sdm::DisplayBuiltIn::GetPanelBrightnessLevel(int*)` | `0x78928` | Readback wrapper. |
| `sdm::DisplayBuiltIn::GetPanelMaxBrightness(unsigned int*)` | `0x78ae8` | Readback wrapper. |
| `sdm::DisplayBuiltIn::HandleBacklightEvent(float)` | `0x83d20` | IPC/event payload creation and dispatch. |
| `sdm::DisplayBuiltIn::GetPanelBrightnessFromLevel(float, float*)` | `0x85dfc` | Raw-panel-level to normalized-float conversion. |
| `sdm::DisplayBuiltIn::SendBacklight()` | `0x9408c` | Reads current panel brightness, then notifies the backlight-event path. |

The string surface is event-oriented:

```text
DisplayBuiltIn::%s: backlight event occurred %f ipc_intf %p
DisplayBuiltIn::%s: Failed to set backlight event
DisplayBuiltIn::%s: Failed to get panel brightness, err %d
*DisplayBacklightEvent
```

## Findings

`SendBacklight()` is a readback-and-notify helper. It loads the hardware
interface pointer at `this+0x160`, calls the hardware-interface virtual at
offset `0x108` with a stack integer pointer, converts the returned integer
brightness to a float, and then dispatches `HandleBacklightEvent(float)` via
the `DisplayBuiltIn` vtable. The function does not call a DRM property writer,
DSI packet sender, or panel-on path.

`HandleBacklightEvent(float)` is also an event wrapper. It logs
`backlight event occurred`, checks the IPC interface pointer at `this+0x3460`,
allocates an 8-byte payload, calls `GetPanelBrightnessFromLevel(float,float*)`,
stores the normalized float at payload offset `0`, stores a cached flag byte at
payload offset `4`, and calls the IPC-interface virtual at offset `0x20` with
operation id `0`. On failure it logs `Failed to set backlight event`; on
success it caches the normalized brightness and a valid flag under the local
mutex. The side effect is outbound IPC/event notification plus cache update,
not a panel start primitive.

`GetPanelBrightnessFromLevel(float,float*)` only normalizes a raw panel
brightness level using cached max/min levels at `this+0x16ec` and
`this+0x16f0`, with `this+0x32cc` as the fractional carry. It returns an error
for out-of-range levels or invalid min/max state. It does not write hardware.

The actual setter branch remains `SetPanelBrightness(float,bool)`: it validates
the normalized brightness, converts it to an integer panel level using the same
cached min/max range, calls the hardware-interface `SetPanelBrightness(int)`
virtual at offset `0xd8`, updates compositor/backlight bookkeeping, and may
tail-call `HandleDemuraScreenRefresh()` on a successful non-deferred path.
That setter path is already bounded by the SDM demura/brightness closure,
DisplayConfig/backlight closure, and the retained Clear brightness/dimming
evidence that drove connector/sysfs brightness to max while lower display proof
stayed dark.

## Decision

Close Silver phone runs whose only new variable is `SendBacklight()`,
`HandleBacklightEvent()`, `IPCBacklightParams`, `DisplayBacklightEvent`, or
`GetPanelBrightnessFromLevel()`.

These names reduce to hardware brightness readback, normalized-value packing,
generic IPC/event dispatch, and local cache maintenance. They do not name a
generated RM69260 command, DRM atomic payload, KMS state tuple, DSI packet, or
lower frame-accounting latch beyond already-accepted brightness and event
families.

Reopen only if source or retained stock evidence names a concrete IPC receiver
action or backlight-event callback that writes a selected-RM payload or changes
`num_bl_frames`, panel brightness, command-DMA line/frame progress, sustained
FPS/frame count, or visible text.

## Next

N-SILVER remains source-only. Do not spend controlled Silver transport on the
backlight-event IPC name alone; keep looking for a concrete stock-generated
payload below the accepted KMS, DSI kickoff, CRTC frame-event, generic vblank,
brightness, and event-proxy paths.
