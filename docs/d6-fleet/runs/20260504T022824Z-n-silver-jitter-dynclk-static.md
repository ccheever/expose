# 20260504T022824Z N-SILVER Jitter/Dynamic-Clock Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Classify stock `DisplayBuiltIn::SetJitterConfig()` and
`DisplayBuiltIn::SetDynamicDSIClock()` before spending recovered Silver
transport on another display-start probe.

No phone command was run. Silver remains transport-unconfirmed after packet-DCS
run `123`; this pass used stock display userspace libraries, stock DRM library
decode, selected DT evidence, and retained live connector inventories.

## Inputs

- `libsdmcore.so`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdmcore.so`
- `libsdmcore.so` SHA-256:
  `f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`
- `libsdmdal.so`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdmdal.so`
- `libsdmdal.so` SHA-256:
  `52c505ba12e380c9d66d949c0bd60a6f088b3cfff82b1a23b13da97095c7bdd3`
- `libsdedrm.so`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdedrm.so`
- `libsdedrm.so` SHA-256:
  `54497fac32cc7aea62a29a5c844d080c1fc5f4f90bbdf272f275c5947c447861`
- Selected RM69260 DT evidence: retained Android selectors
  `ro.boot.dtb_idx=2` / `ro.boot.dtbo_idx=49`; selected panel node
  `qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`.
- Live connector inventories: Clear `068` property list and later ACM
  `134`/first-frame-120 metadata for connector `62`.

## Static Symbols

Relevant stock `libsdmcore.so` symbols:

| Symbol | Address | Static role |
| --- | ---: | --- |
| `sdm::DisplayBuiltIn::SetDynamicDSIClock(unsigned long)` | `0x7ae94` | Built-in dynamic DSI bit-clock wrapper. |
| `sdm::DisplayBuiltIn::SetJitterConfig(unsigned int, float, unsigned int)` | `0x7b160` | Built-in jitter wrapper. |
| `sdm::DisplayBuiltIn::SetBLScale(unsigned int)` | `0x7b740` | Neighboring already-classified `sv_bl_scale` path. |

Relevant stock `libsdmdal.so` symbols:

| Symbol | Address | Static role |
| --- | ---: | --- |
| `sdm::HWDeviceDRM::SetDynamicDSIClock(unsigned long)` | `0x309d4` | Device dynamic-clock stub; returns unsupported. |
| `sdm::HWPeripheralDRM::SetDynamicDSIClock(unsigned long)` | `0x415c4` | Peripheral dynamic-clock cache path. |
| `sdm::HWDeviceDRM::SetJitterConfig(unsigned int, float, unsigned int)` | `0x30908` | Device jitter atomic request path. |
| `sdm::HWPeripheralDRM::SetJitterConfig(unsigned int, float, unsigned int)` | `0x41494` | Peripheral jitter atomic request path. |
| `sdm::HWPeripheralDRM::UpdateTransferTime(unsigned int)` | `0x42074` | Updates transfer-time state used by the pointer property path. |

Useful stock `libsdedrm.so` strings:

- `jitter_config`
- `transfer_time`
- `dyn_bit_clk`
- `dyn_transfer_time`
- `DRMConnector::%s: Connector %d: Setting jitter config; jitter_type: %d, jitter_val: %d, jitter_time: %d`
- `DRMConnector::%s: Connector %d: Setting dynamic bit clk rate %lu`

## Findings

`DisplayBuiltIn::SetDynamicDSIClock()` is guarded by commit-thread locking,
the built-in dynamic-bitclk capability byte, the supported bit-clock vector,
and the current bit-clock value. Unsupported or absent rates return the DAL
unsupported/error code before reaching the lower hook.

The selected RM69260 path does not enable that branch. Retained capability
evidence reports `dyn bitclk support=false`; selected DTBO entry `49` lacks
`qcom,dsi-dyn-clk-enable`, `qcom,dsi-dyn-clk-list`, and
`qcom,dsi-dyn-clk-type`; and the selected mode blobs have
`mdp_transfer_time_us=0`.

The DAL dynamic-clock implementation is also not a fresh first-frame side
effect. `HWDeviceDRM::SetDynamicDSIClock()` returns unsupported. The
peripheral implementation validates state, calls
`HWDeviceDRM::GetSupportedBitClkRate(display_id, requested)`, compares the
returned bit clock to the current mode config, and caches the requested rate at
the peripheral object. It does not directly issue a new atomic connector
property in the decoded call path.

`DisplayBuiltIn::SetJitterConfig()` validates `0 <= jitter_val <= 10` and
`jitter_type <= 2`, then calls the DPU/DAL hook with the same type, value, and
time. The DAL device and peripheral implementations issue two DRM atomic
requests: op `0x59` for jitter config, followed by op `0x58` for a
transfer-time pointer payload.

`DRMAtomicReq::Perform()` dispatches ops `0x58` and `0x59` to the connector
manager. In `DRMConnector::Perform`, op `0x59` uses the connector property id
at object offset `+0x288`. If that property id is zero, the op is a no-op. If
present, the connector stores `jitter_type`, `jitter_val * 100.0`, and
`jitter_time` into a small struct and passes a pointer to that struct through
`drmModeAtomicAddProperty()`. This is the pointer-shaped `jitter_config`
property path.

Connector op `0x58` is a separate pointer-shaped `transfer_time` path. It
checks the property id at connector object offset `+0x284`, writes zero through
the pointer argument, and submits that pointer value with
`drmModeAtomicAddProperty()`. This is not the scalar connector
`dyn_transfer_time` property already tested by Clear `073`.

Retained live connector inventories do not expose the properties required for
those stock paths. Connector `62` property lists include `dyn_transfer_time`,
`sde_drm_roi_v1`, `autorefresh`, `avr_step_state`, `EPT`, `dsc_mode`,
`bpp_mode`, `DEMURA_PANEL_ID`, `bl_scale`, `sv_bl_scale`, `topology_name`,
`topology_control`, `LP`, `brightness`, and dimming properties, but not
`jitter_config`, pointer `transfer_time`, or `dyn_bit_clk`. A retained evidence
search found no historical live `jitter_config` exposure under the Nothing
probe evidence trees.

The selected timing node does carry `qcom,mdss-dsi-panel-jitter = <0x4 0x1>`.
That is useful DT context, but without the live DRM `jitter_config` connector
property it does not name a runnable atomic side effect for the current
RM69260 first-frame path.

## Interpretation

Dynamic DSI bit clock is closed for the selected RM69260 boot path: the live
capability says unsupported, selected DT lacks dynamic-clock props, mode
transfer time is zero, and the decoded lower path mostly gates/caches rather
than issuing a new atomic first-frame side effect.

Jitter config is a real stock source API, but it is not a useful next Silver
run now. The stock path needs pointer-shaped `jitter_config` and
`transfer_time` connector properties. The retained live connector inventories
do not expose those properties, and the already-tested scalar
`dyn_transfer_time` path is different.

Do not spend recovered Silver transport on a jitter, transfer-time, or dynamic
bit-clock build unless a current serial-pinned live property inventory
contradicts the retained inventories and exposes `jitter_config`,
`transfer_time`, or `dyn_bit_clk` on connector `62`. Keep the staged `151`
`sv_bl_scale=65535` capsule as the next attended Silver display slot.
