# Nothing Phone (4a) Pro FocalTech Touch Driver Findings

This note answers the two static questions blocking rung 1 of
[LLP 0157](../llp/0157-visceral-checkpoint-ladder.plan.md): where the stock
FocalTech driver lives, and whether touch reporting waits on display-power
notifications. The artifact handling and evidence boundaries follow
[LLP 0118](../llp/0118-ai-assisted-vendor-blob-reverse-engineering.research.md#35-artifact-provenance-rules).

No vendor-derived binary, extracted filesystem, disassembly, or decompiler
output is tracked here. This document contains metadata and bounded behavioral
conclusions only. All extraction output remains under gitignored `roms-etc/`
or in temporary storage.

## Summary

**Q1 — driver identity and location.** The matching loadable module is
`ft3683g.ko`, stored in `vendor_dlkm` at
`/vendor_dlkm/lib/modules/ft3683g.ko` in build `2603231635`. Its canonical path
inside that build's module metadata is `/vendor/lib/modules/ft3683g.ko`.
Identity confidence is **high for build 2603231635**: its OF alias is
`focaltech,fts_ts`, its description says FocalTech SPI touchscreen, it contains
the exact `FocalTech V4.2 20240407` banner observed on the phone, and its chip
tables and symbols identify `0x5672`. Confidence that the currently installed
`2601281407` build uses the same module name and partition is **medium-high**,
but the exact current-build binary and KMI compatibility are not established.

The N-SILVER `vendor_boot_a` readback contains 344 modules but no FocalTech
module under an obvious or aliased name. It does contain the shared SPI and
notifier modules. This is consistent with the touch module living in
`vendor_dlkm`, not recovery `vendor_boot`. A string inventory of the Silver
`boot_a` kernel also found no FocalTech banner or driver identifier, which
argues against a built-in copy but is not proof of absence.

**Q2 — panel notifier dependence.** The driver **does subscribe to the DRM
panel event notifier**, and after a blank/suspend transition its IRQ reporting
**does depend on a matching post-commit unblank notification**. Confidence is
**high for the 2603231635 module** and **medium-high when transferred to the
current build**. The callback treats:

- `DRM_PANEL_EVENT_BLANK` with `early_trigger=true` as suspend;
- `DRM_PANEL_EVENT_UNBLANK` with `early_trigger=false` as resume;
- `DRM_PANEL_EVENT_BLANK_LP` as suspend; and
- `DRM_PANEL_EVENT_FPS_CHANGE` as informational.

Suspend disables the IRQ and can put the controller to sleep and turn off its
rails. Resume restores power/reset state and enables the IRQ. If Expose uses
this vendor notification ABI, it must trigger an event for
`PANEL_EVENT_NOTIFICATION_PRIMARY` with
`DRM_PANEL_EVENT_UNBLANK`, `early_trigger=false`, and the active panel pointer
after panel enable/commit.

The important qualification is that the driver does **not** wait for an
initial unblank before completing a fresh probe. It powers and initializes the
chip, registers the input device and IRQ, then attempts notifier registration.
Notifier setup failure is logged but does not fail probe. Therefore “no initial
panel-on event” is not the leading explanation for zero events immediately
after a clean bind. The notifier becomes a strong zero-event suspect after any
blank, low-power blank, or equivalent suspend transition.

## Artifact Provenance

Build identities are deliberately kept separate.

| Artifact | Identity | Size | SHA-256 | Use in this note |
|----------|----------|------|---------|------------------|
| N-SILVER `vendor_boot_a` readback acquired 2026-04-14 | Exact Android build is not encoded in the inspected artifact and is **not asserted** | 100,663,296 | `6a5b320d24ea2c93f3088b04c79209e3aa34df99f714b9c4b89426da88a742e8` | Recovery ramdisk module inventory and load order |
| N-SILVER `dtbo_a` readback acquired 2026-04-14 | Same readback set; exact Android build not asserted | 52,428,800 | `4a88150ded1b102cba85b3eac5a55b4db6332e42fee4ecb0b96146bd4c913632` | Cross-build touch bus, GPIO, regulator, and panel wiring |
| Extracted `vendor_dlkm.img` from the local FroggerPro OTA | Partition build fingerprint ends in `2603231635`; build date 2026-03-23 | 57,982,976 | `91bff4786ba0fec29fc8341e1e80f82c8df9d5708a12000738249859385059e5` | Exact touch module, dependency files, and full stock load list |
| Local `FroggerPro_B4.1-260323-1635-image-boot.7z` | `2603231635` boot bundle | 31,138,848 | `9696020af2cc649f32a5d6d903d4cf14a96e341374c34a227a64b937a42a6d0d` | Source for the following boot artifacts |
| Extracted `vendor_boot.img` from that boot bundle | `2603231635` bundle | 100,663,296 | `9fe1550e17ff0cc303601c7f1685bc9a83b5a577f5f40208a4cb4013241c7c4a` | Base-DTB supplier paths |
| Extracted `dtbo.img` from that boot bundle | `2603231635` bundle | 50,331,648 | `9d30e66a4540f6cee3b8fb2583b7fb1ba4025341054d8ae14155c1f9dca71032` | Touch overlay wiring and panel phandle |

The OTA metadata identifies the post-build incremental as `2603231635` and
the device as `FroggerPro`. The extracted `vendor_dlkm` partition independently
identifies itself as Nothing `FroggerPro` / `A069P`, incremental `2603231635`.
The local `25111Pro / 20260204` `.ntpi` container was not needed and was not
unpacked for this investigation.

The phone currently runs `2601281407`. Nothing below treats a `2603231635`
module as load-compatible with that kernel. LLP 0137's stock-KMI warning still
applies.

## Q1 Observed Evidence

### Silver vendor boot inventory

The reusable inspector added with this note reports this shape for the Silver
readback:

- Android vendor boot header v4, 4,096-byte pages;
- one `platform` ramdisk fragment, legacy LZ4 compression;
- 355 CPIO entries and 344 ELF kernel modules;
- `modules.load`: 120 ordered entries, none missing or ambiguous;
- `modules.load.recovery`: 347 ordered entries, none missing or ambiguous.

There is no module path, `.modinfo` field, alias, or `modules.dep` row matching
`focal`, `ft3683`, or `fts_ts`. The recovery list does contain:

| Recovery-list position | Module |
|------------------------|--------|
| 177 | `panel_event_notifier.ko` |
| 190 | `touchpanel_event_notify.ko` |
| 192 | `nt_display_notifier.ko` |
| 215 | `spi-msm-geni.ko` |
| 216 | `q2spi-geni.ko` |

This settles only the recovery root. It cannot establish absence from
`vendor_dlkm` or `system_dlkm` in the same build.

### Exact touch module in 2603231635

`vendor_dlkm` contains the following matching module:

| Field | Value |
|-------|-------|
| Image path | `/vendor_dlkm/lib/modules/ft3683g.ko` |
| Module-metadata path | `/vendor/lib/modules/ft3683g.ko` |
| Size | 502,384 bytes |
| SHA-256 | `182cda93a804fa774818de776f602c9105641cdc71c134b82a4fac201b60f600` |
| `.modinfo` name | `ft3683g` |
| Description | FocalTech touchscreen driver, SPI transport |
| OF alias | `focaltech,fts_ts` |
| Direct `.modinfo` dependencies | `panel_event_notifier,bootinfo,touchpanel_event_notify` |
| Vermagic | `6.6.92-android15-8-maybe-dirty-4k SMP preempt mod_unload modversions aarch64` |

The unintuitive module name is not a chip-ID contradiction. Bounded symbol and
constant inspection identifies an FT5672 upgrade/test implementation and chip
ID `0x5672`, while the module carries the exact stock driver banner. These four
independent identifiers make the match high-confidence.

### Dependency closure and load order

The module's direct `.modinfo` closure is:

```text
ft3683g
├── panel_event_notifier
├── touchpanel_event_notify
└── bootinfo
    └── hapticdrv
```

The build's `modules.dep` expands the `ft3683g.ko` row to
`bootinfo.ko`, `hapticdrv.ko`, `touchpanel_event_notify.ko`, and
`panel_event_notifier.ko`. The module metadata is:

| Module | Size | SHA-256 | Direct dependency |
|--------|------|---------|-------------------|
| `panel_event_notifier.ko` | 16,312 | `9b4150523440efbf05364d613a4bb2701f16f2a502f259275a818cb5a084cb05` | none |
| `touchpanel_event_notify.ko` | 12,608 | `ac515744a3034c3798dc3afede00b98d04cc73caedfa419a1534cfff04e116fe` | none |
| `bootinfo.ko` | 53,448 | `9e2ac3bfbbec139365ce49d19faefddff5ca67d99d226d9a645c158fb11495ba` | `hapticdrv` |
| `hapticdrv.ko` | 151,672 | `1b7acb4263e94801f61ee55e77b0565bc65e5056235a81aca78c158b17d4799a` | none |

The 576-line stock `vendor_dlkm/modules.load` places the relevant first
occurrences in this order:

| Position | Module | Role |
|----------|--------|------|
| 59 | `panel_event_notifier.ko` | Callback registry |
| 72 | `touchpanel_event_notify.ko` | Direct FocalTech dependency; outbound touch-policy notifier in this driver |
| 90 | `hapticdrv.ko` | Transitive dependency through `bootinfo` |
| 97 | `spi-msm-geni.ko` | SPI bus supplier, not an `ft3683g` module dependency |
| 179 | `bootinfo.ko` | Direct FocalTech dependency |
| 366 | `msm_drm.ko` | Panel-event producer in this module set |
| 390 | `ft3683g.ko` | Touch driver |

`msm_drm.ko` and `ft3683g.ko` appear again at positions 550 and 574. This is a
broad, duplicate-bearing product load list; the second loads are expected to
be harmless “already loaded” attempts, not distinct driver instances.

`spi-msm-geni.ko` has `.modinfo` dependency `qcom_ipc_logging`, but its
`modules.dep` row has no module dependency and no `qcom_ipc_logging.ko` exists
in the extracted DLKM roots. The consistent inference is that this symbol
provider is built into the matching kernel. `q2spi-geni.ko` is adjacent in the
stock list but the touch DT node targets ordinary QUPv3 SE8 SPI; no evidence
connects FocalTech to Q2SPI.

`nt_display_notifier.ko` is not a direct or transitive `ft3683g` dependency.
The actual touch power subscription is through `panel_event_notifier.ko`.

### Bus, pinctrl, GPIO, and regulator suppliers

Both the Silver readback DTBO and the `2603231635` DTBO contain matching Kera
touch overlays. The runtime-shaped variants describe:

| Requirement | Static evidence | Supplier |
|-------------|-----------------|----------|
| SPI device | `focaltech_tp@0`, `reg = <0>`, `spi-max-frequency = <12000000>`, `compatible = "focaltech,fts_ts"` | `qupv3_se8_spi` at `/soc/qcom,qupv3_2_geni_se@8c0000/spi@880000`, compatible `qcom,spi-geni`; host driver `spi-msm-geni.ko` |
| SPI pinctrl | Controller states `default` and `sleep` | Kera TLMM at `/soc/pinctrl@f000000`, compatible `qcom,kera-tlmm`; MOSI, MISO, CLK, CS active groups and an SE8 sleep group |
| Touch interrupt | TLMM pin 13, interrupt flags `0x2008` | Same Kera TLMM provider; maps to observed Linux GPIO 525 when the TLMM base is 512 |
| Touch reset | TLMM pin 16, active-high flag value 0 | Same Kera TLMM provider; maps to observed Linux GPIO 528 |
| `vdd` | Supply fixup `L22B`; driver requires a valid `vdd` regulator and requests 3.3 V | RPMh regulator `pmxr2230_l22`, range 2.7–3.4 V |
| `iovcc` | Supply fixup `L1G`; present in matching overlays; the driver tolerates lookup failure but enables it when valid and conditionally requests 1.2 V | RPMh regulator `pm_v6g_l1`, range 1.15–2.0 V |
| Display association | Full display-bearing variants add a `panel` phandle to the touch node | RM69260 BOE DRM panel node in the matching full-board overlay |

The overlay enables the otherwise disabled SE8 SPI controller and declares
`qcom,touch-active = "focaltech,fts_ts"`. No touch-child `pinctrl-*` property is
needed: the SPI controller owns bus-pin states, while the touch driver requests
the two TLMM GPIOs directly from its vendor properties.

The DTBO is a multi-board collection. It has 11 FocalTech variants with the
runtime-matching TLMM pins; six full display-bearing variants add the panel
phandle and five smaller variants do not. The raw collection does not record
which entry the phone selected. The live GPIOs, dimensions, touch count, and
panel identity all match the full-board family, but the exact selected entry
would require a live flattened DT capture or bootloader selection metadata.

### Firmware requirement

The module asynchronously requests a panel-specific firmware name of the form
`focaltech_ts_fw_<module>.bin`; the only module-list name observed is `boe`.
However, failure to obtain that external firmware does not abort probe. The
upgrade worker falls back to firmware data referenced by the module's internal
module list, restores IRQ state, and continues. The module also names
`FT3683G_Conf_MultipleTest_BOE.ini`, but that is test configuration rather than
a bind prerequisite.

Assessment: missing external firmware is a **lower rung-1 risk than LLP 0157
previously assumed** for this build. It can still affect version/update
behavior, so the attended run should wait for the asynchronous upgrade worker
to finish before treating an early tap as a negative.

## Q1 Assessment

| Conclusion | Confidence | Limitation |
|------------|------------|------------|
| The matching driver is `ft3683g.ko` in `vendor_dlkm` | High for `2603231635`; medium-high for current `2601281407` | Exact current-build `vendor_dlkm` was not available |
| It is loadable, not merely built in | High for `2603231635` | A different build could change packaging |
| Silver recovery `vendor_boot` does not contain it | High | Says nothing about Silver's corresponding `vendor_dlkm` |
| The supplier map is QUPv3 SE8 SPI + Kera TLMM + RPMh `L22B`/`L1G` | High across the two inspected DTBO sets | Exact bootloader-selected overlay is not recorded |
| External firmware is not required to complete probe in this module | High for `2603231635` | Exact current module could differ |

The artifact that would close the remaining Q1 gap is the exact
`vendor_dlkm_a` logical partition, or an exact matching OTA/service archive,
for installed build `2601281407`, together with that build's `modules.dep`,
`modules.load`, and `ft3683g.ko` hash. For the dated Silver readback as a
separate provenance root, its same-boot `vendor_dlkm_a` readback would answer
the packaging question without assuming its build identity.

## Q2 Observed Evidence

### Imports, symbols, and device tree

The `2603231635` `ft3683g.ko` imports:

- `of_drm_find_panel`;
- `panel_event_notifier_register` and unregister;
- `touchpanel_event_call_notifier`; and
- the expected workqueue, IRQ, SPI, GPIO, and regulator APIs.

Local symbols include an active-panel pointer, a notifier initializer, a panel
callback, and distinct resume and suspend work functions. The notifier
initializer reads the touch node's `panel` phandle, resolves it with
`of_drm_find_panel`, then registers as primary touch client 0 for primary panel
tag 1. This matches the notifier module's enum metadata:

- primary panel tag = 1;
- primary touch client = 0;
- blank = 1, unblank = 2, low-power blank = 3, FPS change = 4.

The full-board DTBO variants independently connect the FocalTech node's
`panel` property to the known RM69260 BOE DRM panel node. This turns the symbol
evidence into a board-specific subscription path.

Across the extracted `2603231635` vendor module set, `msm_drm.ko` is the
observed importer of `panel_event_notification_trigger`. It loads before the
first FocalTech occurrence and directly depends on
`panel_event_notifier.ko`. This is the stock event producer.

`touchpanel_event_notify` is also a direct module dependency, but this driver
only imports its call-notifier entry point; no registration API from that
module is imported. It is not the display-power callback path.

### Callback behavior

Bounded control-flow inspection gives the following event contract:

| Event | Accepted phase | Touch action |
|-------|----------------|--------------|
| `DRM_PANEL_EVENT_BLANK` | `early_trigger=true` | Cancel pending resume and queue suspend |
| `DRM_PANEL_EVENT_UNBLANK` | `early_trigger=false` | Cancel pending suspend and queue resume |
| `DRM_PANEL_EVENT_BLANK_LP` | Phase is not used as a gate | Queue suspend |
| `DRM_PANEL_EVENT_FPS_CHANGE` | Either | Record/log old and new FPS; no power transition |

A post-commit blank is explicitly ignored, as is a pre-commit unblank. During
ordinary suspend the driver disables the IRQ before sleep/power work. Ordinary
resume restores the controller and enables the IRQ.

### Probe behavior and the initial-event qualification

Probe does the following before notifier registration:

1. parse DT and request reset/IRQ GPIOs;
2. acquire and enable power supplies;
3. identify and initialize the controller;
4. register the input device and threaded IRQ;
5. start firmware-upgrade work; and only then
6. initialize the panel notifier.

The IRQ-disabled and suspended state fields begin clear. A notifier-init error
is logged and probe still returns success. No notifier retry path was observed.

That means a fresh successful probe can report touch without first receiving
an unblank. Conversely, if the driver receives blank/low-power blank, or is
otherwise left in its suspend work state, only the correctly phased unblank
path restores ordinary IRQ reporting.

## Q2 Verdict and Required Expose Event

**Verdict:** touch reporting is display-notifier-dependent after a display-off
transition, but it is not gated on an initial display-on event after fresh
probe.

If Expose retains this vendor driver and notifier module, its display path must
construct the notifier's panel-event record and call
`panel_event_notification_trigger` with:

- tag: `PANEL_EVENT_NOTIFICATION_PRIMARY`;
- event: `DRM_PANEL_EVENT_UNBLANK`;
- phase: `early_trigger=false` (post-commit);
- panel: the same active `drm_panel` pointer used by the touch node's `panel`
  phandle.

For a later display-off sequence, emit `DRM_PANEL_EVENT_BLANK` with
`early_trigger=true` before commit, or the appropriate low-power blank event,
and always pair it with the post-commit unblank above when the panel returns.
Do not substitute `touchpanel_event_notify` or `nt_display_notifier`; neither
is the FocalTech display-power subscription shown here.

The panel device should be registered before `ft3683g.ko` probes. If
`of_drm_find_panel` fails at that moment, touch probe continues without a
working panel subscription and no later retry was found. Stock avoids this
ordering hazard by loading its DRM producer before the FocalTech module in the
full module list.

Confidence is **high for the exact `2603231635` module behavior**. Confidence
for the installed `2601281407` behavior is **medium-high**, supported by the
same observed banner/chip identity and cross-build DTBO wiring, but only the
exact current-build module would remove the transfer assumption.

## Rung-1 Risk Picture

Static evidence changes the risk ranking in both directions.

Risk reduced:

- The driver is found and is loadable; no new touch driver is needed for the
  first experiment if a KMI-matched stock module is available.
- Bus, GPIO, pinctrl, and regulator suppliers are identified.
- Missing optional external firmware should fall back to module-resident data.
- A clean probe does not require Expose to synthesize an initial unblank before
  the first finger test.

Risk retained or sharpened:

- The only exact FocalTech binary inspected is from `2603231635`, not the
  installed `2601281407` build. Loading it against a mismatched kernel would be
  an unjustified and potentially misleading test.
- The SPI controller is a supplier, not an `ft3683g` module dependency;
  loading only the `modinfo` closure can still leave no `spi8.0` device.
- A panel-notifier failure is nonfatal at probe, creating exactly the confusing
  “driver present, notification path absent” state.
- After any accepted blank event, omission or mis-phasing of unblank leaves the
  IRQ disabled. “Driver present, zero events” remains a strong notifier
  signature in that state.
- Loading touch before the DRM panel exists can permanently miss notifier
  registration for that probe instance.

## What to Collect Next

Static collection, highest value first:

1. Exact `vendor_dlkm_a` from build `2601281407`, with image hash, extracted
   `ft3683g.ko` hash, `.modinfo`, `modules.dep`, and `modules.load` positions.
2. Exact current `vendor_boot_a` and `dtbo_a` hashes plus the bootloader-selected
   DT entry, or a clean live flattened DT capture, to prove the active `panel`
   phandle rather than infer it from the collection.
3. If external firmware behavior matters beyond first input, metadata-only
   presence/hash for `focaltech_ts_fw_boe.bin`; do not add the firmware itself.

For the scarce attended rung-1 run, validation should distinguish the failure
classes already identified rather than rediscover them: confirm the exact
module hash/KMI, confirm `spi8.0` and the `fts_ts` binding, wait for firmware
work to settle, record whether notifier registration found the panel, record
IRQ enable/disable transitions around panel events, and only then tap while
capturing evdev.

## Decision Points

| Question | If yes | If no |
|----------|--------|-------|
| Is a KMI-matched current-build `ft3683g.ko` available? | Use the known stock closure and supplier order. | Do not substitute the 260323 binary; acquire the exact partition or choose a matching kernel/artifact set. |
| Does probe find and register the active panel? | Test a post-commit unblank, then finger input. | Fix panel registration/order; a successful input-device probe is not enough. |
| Has the driver accepted a blank or low-power blank? | Require the exact post-commit unblank event before judging touch. | Initial reporting should not need a synthetic event; investigate IRQ/SPI/power instead. |
| Does `spi8.0` exist before loading touch? | Proceed to regulator/GPIO and chip-ID evidence. | Load/fix QUPv3 SE8 GENI SPI and its pinctrl/clock suppliers first. |
| Does firmware request fail but fallback complete? | Wait for IRQ restoration, then test. | Treat upgrade-worker state as a distinct blocker; do not collapse it into notifier failure. |

## Reusable Vendor Boot Inspector

The host-only tool is documented in
[`tools/vendor-boot-inspect/README.md`](../tools/vendor-boot-inspect/README.md).
It supports Android vendor boot headers v3 and v4, gzip and LZ4 legacy/frame
ramdisks, concatenated `newc`/CRC CPIO archives, ELF `.modinfo`,
`modules.load*`, and `modules.dep`. It prints metadata without extraction by
default and refuses tracked extraction destinations outside `roms-etc/`.

Run it with:

```sh
python3 tools/vendor-boot-inspect/vendor_boot_inspect.py path/to/vendor_boot.img
python3 tools/vendor-boot-inspect/vendor_boot_inspect.py --json path/to/vendor_boot.img
tools/vendor-boot-inspect/run-tests.sh
```
