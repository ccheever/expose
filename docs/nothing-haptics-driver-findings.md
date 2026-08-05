# Nothing Phone (4a) Pro — Haptics Driver Findings

Answers [LLP 0157](../llp/0157-visceral-checkpoint-ladder.plan.md) open question 3
("what haptics part is on the Nothing 4a Pro, and does it expose force feedback
through evdev"), which gates rung 1b — "it clicks back."

Method and shape follow [Nothing FocalTech Touch Driver Findings](./nothing-focaltech-touch-driver-findings.md).
Evidence is metadata, symbols and strings only; no vendor binary is committed,
per [LLP 0118](../llp/0118-ai-assisted-vendor-blob-reverse-engineering.research.md).

**Build provenance:** all module evidence is from archive
`FroggerPro_B4.1-260323-1635` (`2603231635`), extracted at
`~/expose-build/firmware/nothing-4a-pro/ota-payload/…/vendor_dlkm.erofs/lib/modules`.
The device runs `2601281407`. The same transfer assumption noted in the
FocalTech findings applies here and is not re-argued.

## Answer

**Yes — there is a standard Linux force-feedback path, and rung 1b rides the
same evdev surface rung 1 already uses.**

`qcom_hv_haptics.ko` registers an input device with force feedback:

| Field | Value |
| --- | --- |
| Module | `qcom_hv_haptics` |
| Description | Qualcomm Technologies, Inc. High-Voltage Haptics driver |
| License | **GPL** |
| `vermagic` | `6.6.92-android15-8-maybe-dirty-4k SMP preempt mod_unload modversions aarch64` |
| `depends` | `qti_battery_charger`, `rproc_qcom_common` |
| Force-feedback symbols | `input_ff_create`, `input_ff_destroy` |
| Input symbols | `input_register_device` |

`input_ff_create` is the kernel's standard force-feedback registration. A
driver calling it exposes an `/dev/input/eventN` node that accepts `EVIOCSFF`
uploads and `EV_FF` play events. That is the ordinary, documented Linux
interface — not a vendor sysfs or ioctl surface.

The practical consequence for the ladder: rung 1b is **cheap**. The
`product/input-evdev` reader and the rung-1 payload already open, enumerate and
match evdev nodes by device name. Playing an effect is an ioctl and a write on
a node discovered the same way touch is.

## The six candidates, and why this one

`vendor_dlkm` carries 321 modules; six are haptics- or vibrator-related.

| Module | `depends` | FF symbols | Read |
| --- | --- | --- | --- |
| `qcom-hv-haptics.ko` | `qti_battery_charger`, `rproc_qcom_common` | **yes** | The force-feedback path. |
| `hapticdrv.ko` | *(none)* | no | Named in `ft3683g`'s dependency chain. No FF, no dependencies — most likely a vendor shim, not the actuator driver. |
| `haptic.ko` | `smem` | no | Shared-memory-backed; not an FF provider. |
| `swr_haptics_dlkm.ko` | `swr_dlkm`, `qti_battery_charger`, `rproc_qcom_common` | no | SoundWire haptics transport. |
| `leds-qpnp-vibrator-ldo.ko` | *(none)* | no | LED-class vibrator LDO; a simpler on/off path, not FF. |
| `aw882xx_dlkm.ko` | — | no | Awinic smart-amp; audio, matched only by name pattern. |

Note that `hapticdrv.ko` — the module the FocalTech dependency chain pointed at
— is **not** the force-feedback driver. That edge was a useful lead and a
misleading one; following it alone would have missed `qcom-hv-haptics`.

## Dependency and load-order implications

`qcom-hv-haptics` needs `qti_battery_charger` and `rproc_qcom_common` before it
can bind. Both sit on the PMIC/remoteproc side — the same GLINK-adjacent family
that returned `ECOMM` during the USB role-swap work
([LLP 0133](../llp/0133-vendor-hal-and-learning-the-dance.explainer.md)). That
is not evidence of difficulty here, but it does mean the rung-1b module list is
not simply "one more `.ko`": the charger and remoteproc chain must come up
first, and remoteproc implies firmware loading.

The `vermagic` string matches `ft3683g.ko` exactly, so haptics carries the same
KMI question as touch and no additional one.

## Substrate classification

Mainline has `drivers/input/misc/qcom-spmi-haptics.c` for SPMI haptics on older
Qualcomm PMICs. It is **not** the same driver: no `qcom-hv-haptics.c` appears
upstream in the sources checked. So this is a downstream Qualcomm driver —
Tier 3 under [LLP 0137](../llp/0137-kernel-and-vendor-hal-bootstrap-substrate.decision.md).

It is **GPL**, which matters. Per LLP 0133, Qualcomm publishes open-source
counterparts on CodeLinaro, so the source is plausibly obtainable rather than
being a binary to reverse. That is a materially better position than a
proprietary blob, and it means the eventual native path is porting rather than
protocol archaeology.

Under [LLP 0156](../llp/0156-which-subsystems-are-actually-island-shaped.research.md)'s
taxonomy this is **shape 2** (kernel driver, no open equivalent), not shape 4.
LLP 0156 listed haptics as one of only two genuinely Tier 4 island-eligible
subsystems; this evidence narrows that. A *basic click* is a kernel-driver
problem with a standard userspace interface. Only tuned waveform quality would
plausibly reach for vendor userspace, and that is a refinement question, not a
rung-1b question.

## Confidence and limits

| Conclusion | Confidence | Limitation |
| --- | --- | --- |
| `qcom_hv_haptics` is the FF driver | High | Symbol presence in the `2603231635` module; not observed binding on hardware. |
| Rung 1b can use the evdev FF interface | High | `input_ff_create` implies the interface; the specific effect types supported (`FF_RUMBLE` vs `FF_PERIODIC`) were **not** determined. |
| `hapticdrv` is a shim, not the actuator driver | Medium | Inferred from absent FF symbols and absent dependencies; not confirmed by reading its code. |
| Not upstream | Medium-high | Based on a source search for the filename, not an exhaustive tree diff. |

## Not determined

1. **Which FF effect types the driver supports.** `FF_RUMBLE` is the simplest to
   drive; `FF_PERIODIC` with a custom envelope is what tuned haptics needs.
   Determines how good the first click feels, not whether it happens.
2. **Whether it needs vendor waveform or calibration data to produce any
   output**, versus only to produce a *good* output.
3. **The actuator part itself** (LRA model, resonant frequency) — would come
   from DTBO, which was not inspected.
4. **Open question 4, the Glyph.** Not investigated. Still open.

## Next

Add `qcom-hv-haptics` and its `qti_battery_charger` / `rproc_qcom_common`
prerequisites to the rung-1b module list, after the rung-1 touch chain.
Enumerate `/dev/input/event*` for an FF-capable node by the same name-matching
path `product/input-evdev` uses for touch, and query supported effect types on
the device rather than guessing them from strings.

## Provenance note

This inventory was performed directly rather than delegated: two agent runs
tasked with it were killed (exit 144) at the same point, while writing an
FDT/DTB parser. That parser was not required to answer the question. The
remaining DTBO-dependent items above are the part that motivated it.
