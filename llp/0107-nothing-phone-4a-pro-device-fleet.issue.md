# LLP 0107: Nothing Phone (4a) Pro Device Fleet

**Type:** Issue
**Status:** Active
**Systems:** Hardware, Device Support, Operations
**Author:** Charlie Cheever / Claude Opus 4.6
**Date:** 2026-04-12
**Revised:** 2026-08-23 (N-BLACK-CASE completed rung 7b and returned to exact stock)
**Related:** LLP 0091, LLP 0103, LLP 0104, LLP 0105, LLP 0106, LLP 0109, LLP 0113, LLP 0122, LLP 0123

## Summary

This document tracks the **physical inventory of Nothing Phone (4a) Pro (`FroggerPro` / `A069P`) units** used as Expose's primary hardware research platform, and records the operational rules that govern which unit is allowed to take which kinds of risk.

It exists because of a concrete operational lesson from LLP 0106:

> **A single research phone is a single point of failure.** When the only unit is EDL-bricked, the primary hardware track stalls until either the recovery path lands or a replacement arrives. Weeks of schedule slip can turn on one bad `init_boot` write.

The response is a small fleet with deliberately differentiated roles, so experiments that might brick a device can run on a unit whose loss is recoverable, while a known-good unit remains available for the work that must not stop.

## Fleet strategy

### Redundancy rationale

The fleet should be:

- **small enough** that maintenance is not a program in itself
- **large enough** that at least one unit is always in a known-good state while another is under active experimentation
- **visually differentiated** so operators can identify units at a glance without reading serial numbers off the back of each phone

Three units is the minimum useful number:

- 1 working unit under active experimentation (acceptable to brick)
- 1 reserve / known-good unit (must not be risked until the primary brick recovers)
- 1 deep reserve (absorbs the case where both an experiment and the recovery go wrong)

Two is too few: the moment the experimental unit bricks, the reserve is immediately consumed and there is no longer any redundancy. One was the state that produced LLP 0106; the recovered pink unit does not erase that lesson.

Color differentiation remains preferred, but the 2026-04-28 replacement order
arrived as another silver unit rather than black. Because Unit 2 and Unit 3 are
both silver, the new Unit 3 is referred to as **Clear** while it has the clear
case installed. If that case is removed, the unit needs another external label
before it shares the bench with Unit 2.

### Acceleration posture

On 2026-04-28 the operator explicitly accepted higher hardware risk in exchange
for faster progress toward running Expose-controlled software on real
`FroggerPro` hardware, including buying another replacement phone if needed.
The cost of replacing a bricked unit (1-2 days of delay and a few hundred
dollars per phone) is explicitly preferred over the cost of slowing the project
to preserve any single phone. Risk decisions optimize for forward velocity,
not phone preservation.

The fleet policy therefore changes from "keep silver safe by default" to:

> **Keep one recovery path and one replacement candidate, not one sacred phone.**

Under this posture:

- all three Nothing units (pink, silver, Clear) are experiment-capable
- pink remains the primary `init_boot` / early-userspace experiment unit because of accumulated state and recovery experience there, not because the others are sheltered
- silver is a second experiment lane with a captured Linux-side baseline as of 2026-04-28
- Clear is a third experiment-capable unit with stock and post-unlock baselines captured on 2026-04-28
- replacement units are ordered when the fleet drops to fewer than two simultaneously usable phones, not preemptively
- risk is controlled by evidence quality, host recovery readiness, and explicit write scope, not by permanently sheltering one color

### Risk policy

At any given time, each unit has exactly one **risk tier**:

| Tier | Meaning | Allowed operations |
|---|---|---|
| **Experiment** | This unit is available for persistent-flash risk. | All reversible probes; persistent `init_boot` / `boot` / `vendor_boot` flashes are allowed when the experiment requires them. The LLP 0107 evidence-discipline checklist (baselines + write scope + named recovery route) is captured before the write so the result is interpretable, but it does not gate the write. |
| **Known-good reserve** | This unit is being held bootable, usually as temporary cover while a sibling unit is in EDL recovery. | Stock capture, unlock, temporary `fastboot boot` probes only. No persistent partition writes outside stock restore. Used situationally, not as a permanent fleet role. |
| **Deep reserve** | Sealed or minimally touched. | Unboxing, OEM unlock, first `adb` handshake. Held at stock until needed. |

The original policy preferred exactly one unit per tier. The accelerated
2026-04-28 posture allows any number of simultaneous Experiment units. The
project no longer reserves a phone purely so the fleet has a sacred backup;
replacement units are ordered when the working fleet would otherwise drop
below two usable phones.

The conditions previously gating "two simultaneous Experiment units" (recovery
path known, fresh baselines, documented write set) are now treated as
**evidence quality recommendations**, not gates. They make a brick
recoverable and interpretable, but they do not block a write that has been
decided on for velocity reasons.

Tier rotations remain recorded in this document for traceability.

### Evidence discipline (formerly "Hard rule")

The original hard rule against blind persistent `init_boot` flashes was retired
on 2026-04-28 along with the rest of the silver-protective posture. The
operator has accepted that an `init_boot` brick is a recoverable cost (LLP 0113
proved the recovery path on pink) rather than a project-ending failure.

What remains is evidence discipline, because that pays for itself even on
unbricked phones:

- before any persistent partition write, capture or refresh the unit's stock
  and bootloader baselines so the post-write delta is interpretable
- record the target partition, slot, input image SHA-256, intended stock
  restore image SHA-256, and the named recovery route in the evidence bundle
- prefer flash/restore drills over one-way writes when the work doesn't
  require the post-write state to persist

This is not a gate on the write happening. It is a request that, when the
write does happen, the project has the evidence to learn from it.

The single most important rule in this document is now: **bricks are
recoverable; ambiguity is not.** Capture evidence first.

## Unit registry

### Summary table

| Label | Color | Model | Capacity | SKU | Manufacture date | Tier | Status |
|---|---|---|---|---|---|---|---|
| **Pink** | Pink | A069P | 12 GB / 256 GB | A10400316 | 2026-02-10 | **Experiment** | **Recovered from EDL to Android/ADB on 2026-04-27 per LLP 0113; persistent source-kernel stage0 `boot_a` flash/restore passed on 2026-04-29 UTC per LLP 0114** |
| **Silver / Unit 2** | Silver | A069P | TBD | TBD | TBD | **Experiment** | **Linux-side baseline captured; non-persistent source-kernel built-in initramfs PID 1 probes succeeded, and a persistent source-kernel stage0 `boot_a` flash/restore drill passed on 2026-04-28 per LLP 0114** |
| **Clear / Unit 3** | Silver | A069P | 12 GB / 256 GB | A10400339 | 2026-03-14 | **Experiment-capable reserve** | Silver phone in clear case; retail-box identifiers and first stock captures recorded on 2026-04-28; bootloader unlocked; non-persistent source-kernel and 30-second stage0 control-plane probes returned to Android |
| **N-BLACK-CASE / Unit 4** | Black, clear case | A069P | 8 GB / 128 GB | A10400333 | 2026-07-07 | **Experiment (unlocked)** | EEA build `2604241447`; bootloader unlocked 2026-08-22 UTC; exact-build rung-7b candidate and stock `boot_a` restore staged on Bones, read-only preflight passed |
| **N-BLACK / Unit 5** | Black, uncased | A069P | 12 GB / 256 GB | A10400338 | 2026-05-12 | **Experiment (unlocked)** | Retail, stock Android, and locked-bootloader intake complete on Bones; non-EEA build `2603231635`; **bootloader unlocked 2026-08-23 UTC by owner instruction for the rung-6/12 lane** — userdata wiped, stock `2603231635` retained, USB debugging re-enabled post-wipe |

**Current fleet state (revised 2026-08-21):** the pink unit has been recovered from
Qualcomm `9008` EDL to stock Android with authorized `adb` per LLP 0113 and has
already proven persistent `init_boot_a` stock, build-prop, and minimal-wrapper
flows per LLP 0114. On 2026-04-29 UTC it also passed the Windows-bench
persistent source-kernel stage0 `boot_a` flash/restore drill: Android returned
with `/proc/version` showing `kleaf@expose-persist-stage0-001`, then stock
`boot_a` restore returned it to `kleaf@build-host`. The silver unit is now an
active second experiment lane for Linux-side reversible boot work: source-built
`boot.img` probes with built-in
initramfs payloads ran both shell and native `/expose-init` as PID 1 via
non-persistent `fastboot boot` and returned to stock Android. On 2026-04-28 it
also passed the first persistent source-kernel stage0 `boot_a` flash/restore
drill: Android returned with `/proc/version` showing
`kleaf@expose-persist-stage0-001`, then stock `boot_a` restore returned it to
`kleaf@build-host`. The newly arrived third unit is another silver unit in a
clear case, so its bench name is
**Clear**. Clear's first stock Android and locked bootloader captures are now
recorded, and its bootloader was unlocked after the operator confirmed the
device-side prompt. Clear has completed both a clean source-kernel
`fastboot boot` probe and a 30-second native PID 1 stage0 control-plane probe,
then returned to stock Android, so it is now an experiment-capable reserve
rather than a sealed or locked reserve. Units 4 and 5 have arrived and their
retail and visual identities are recorded below. Their first ADB handshakes,
stock captures, and locked bootloader captures completed on the Bones Mac mini
on 2026-08-21 local time (2026-08-22 UTC). Both units were subsequently
promoted to experiment roles and unlocked by explicit owner instruction:
N-BLACK for rung 6/12, and N-BLACK-CASE for rung 7b. Both retained their named
stock build after the unlock wipe.

### Pink unit (current primary)

Full identity from the retail box:

- **Retail name:** Nothing Phone (4a) Pro
- **Codename:** `FroggerPro` (per LLP 0122)
- **Model:** `A069P`
- **Color:** Pink
- **RAM / ROM:** 12 GB / 256 GB
- **SKU:** `A10400316`
- **EAN / barcode:** `6974434228238`
- **Serial number:** `003163628001520`
- **IMEI (1):** `356396150634360`
- **IMEI (2):** `356396150634378`
- **Manufacture date:** 2026-02-10
- **Lifecycle carbon footprint (as labeled):** 50.5 kg CO₂e
- **Charger spec on box:** 2.5–50 W USB PD
- **Country of manufacture:** China
- **Manufacturer / EU importer:** Nothing Technology, Bedford (UK) / NL EU rep

SoC and bootloader identity are inherited from LLP 0122 because this device is part of the same `FroggerPro` / `SM7750` family:

- SoC: Qualcomm `SM7750` (`sun` board)
- GPU: Adreno (open Vulkan via Mesa Turnip per LLP 0091)
- Stock boot chain: separate `boot`, `init_boot`, `vendor_boot`, `dtbo`, `vbmeta*` partitions per LLP 0122 and LLP 0066
- Pre-brick stock build fingerprint (from LLP 0122): `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`

**Per-unit bootloader identifiers** (confirmed to belong to this pink unit, previously captured in LLP 0106):

- HWID: `002d80e101cf0000`
- PK hash prefix: `3118d4be87c9eea4`
- Pre-brick active slot: `a`
- Pre-brick bootloader state: `unlocked: yes`

These are the identifiers that an EDL recovery programmer must match. They are pinned here in addition to LLP 0106 because LLP 0107 is the canonical per-unit registry and LLP 0106 is scoped to a single recovery incident.

**Current status (updated 2026-04-29):** this is the unit documented as EDL-bricked in LLP 0106 and recovered in LLP 0113. The incident timeline is:

1. **2026-02-10** — manufactured (per box label)
2. **2026-04-10** — first stock capture recorded in LLP 0122; device was unlocked and booting normally
3. **Between 2026-04-10 and 2026-04-12** — a modified `init_boot` image was flashed; device fell out of Android and ordinary fastboot and landed in host-visible Qualcomm `05c6:9008` EDL / QDL mode
4. **2026-04-12** — LLP 0106 opened to define the recovery plan; `bkerler/edl` with a near-match Nothing programmer was rejected with Sahara error `0x29`
5. **2026-04-20** — Curetech Electronics, a third-party repair shop the unit had been handed to for external evaluation, returned a preliminary diagnosis by email: the device "receives power but is not progressing through the normal startup protocol," which they attributed to likely failure of "core internal components, such as the main storage and processor," and recommended against repair unless for data recovery. We do not treat that diagnosis as authoritative. It is inconsistent with the existing repo evidence: the unit still enumerates reliably as Qualcomm `05c6:9008`, which requires the SoC Primary Bootloader and the USB path to be operating; Sahara handshake has been reached with only signed-programmer rejection (`0x29`), not transport or storage failure; and the brick is traceable to a specific software event (the modified `init_boot` flash in step 3), not a hardware fault. The shop almost certainly did not identify the device as being in 9008/EDL. Pick the unit up and continue recovery along LLP 0106.

6. **2026-04-27** - Windows `NothingFlashTool` with the staged `25111Pro` service package recovered the unit to stock Android / authorized `adb`; see LLP 0113 for the field guide and evidence paths
7. **2026-04-29 UTC** - Windows `fastboot flash boot_a` of the source-kernel stage0 probe booted Android with `kleaf@expose-persist-stage0-001`, then Windows `fastboot flash boot_a` of the fresh stock readback restored Android to `kleaf@build-host`; see LLP 0114 for the evidence bundle

Recovery work on this unit is now tracked by LLP 0113. LLP 0106 remains historical context for the original EDL-brick plan.

### Silver unit (second experiment candidate)

- Physically present by 2026-04-14 and attached to the Windows validation host
- Confirmed over `adb` as model `A069P` / device `FroggerPro`
- Confirmed on stock build family `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- Confirmed on active slot `_a` before the read-only EDL round-trip
- Completed the LLP 0109 read-only Windows validation using the staged `25111Pro` service package and returned to normal `adb`
- Fresh Linux-side acceleration baseline captured on 2026-04-28:
  - stock-state bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T100812Z/`
  - bootloader-state bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T100822Z-silver-linux-20260428/`
  - restore-set review: `/home/ccheever/expose-build/firmware/nothing-4a-pro/restore-set-review/20260428T100915Z/`
  - post-capture Android state: `sys.boot_completed=1`, slot `_a`
  - restore-set status: `adjacent-staged-set-only`; live build and bootimage incremental remain `2601281407`, while the staged archive is `2603231635`
- Persistent source-kernel stage0 `boot_a` flash/restore drill passed on
  2026-04-28:
  - evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/persistent-boot-drill/20260428T235139Z-persistent-boot-a-stage0-handoff-001-silver-fastboot-retry/`
  - probe image SHA-256: `cefeb5f4ba27a62326bdff6c3ff50e903146117463ce5a799050d438ab93a821`
  - stock `boot_a` restore image SHA-256: `b15be8573819b82f2ecd16f54417e7a922279fe7cbcd8d91caec7f6ba2e23219`
  - result: `boot_a` probe flash and stock restore both wrote `OKAY`;
    Android returned after each; probe kernel marker was
    `kleaf@expose-persist-stage0-001`; post-restore marker was
    `kleaf@build-host`

Known missing registry data:

- retail box identifiers for this unit have not yet been copied into the repo
- capacity, SKU, serial number, IMEIs, and manufacture date still need to be recorded if this unit is going to remain in the long-term fleet registry

Operational rule for this unit:

- prefer using silver to validate Linux-side automation and parallel kernel / boot-chain probes
- when a persistent partition write is going to happen, capture the target partition, slot, input image SHA-256, stock restore image SHA-256, and host recovery route into the evidence bundle so the result is interpretable
- do not treat old "silver reserve" language in LLP 0123 as current policy after this revision

### Clear / Unit 3 (replacement reserve)

Full identity from the retail-box photo recorded on 2026-04-28:

- **Retail name:** Nothing Phone (4a) Pro
- **Codename:** `FroggerPro` (per LLP 0122)
- **Model:** `A069P`
- **Color:** Silver
- **Bench identifier:** Clear case
- **RAM / ROM:** 12 GB / 256 GB
- **SKU:** `A10400339`
- **EAN / barcode:** `6974434228221`
- **Serial number:** `00339362A001843`
- **IMEI (1):** `356396150785584`
- **IMEI (2):** `356396150785592`
- **EID:** `89033023553429010000056771400176`
- **Manufacture date:** 2026-03-14
- **Lifecycle carbon footprint (as labeled):** 50.5 kg CO2e
- **Charger spec on box:** 2.5-50 W USB PD
- **Country of manufacture:** China

Operational record and rule for this unit:

- Developer Options and USB debugging were enabled before the unlock attempt, and the OEM-unlocking toggle was reported enabled by the operator
- first stock Android capture: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T192857Z/`
- first locked bootloader capture: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T192910Z-clear-unit3/`
- captured stock state matches the box serial `00339362A001843`, model `A069P`, device `FroggerPro`, platform `sun`, SoC `SM7750`, build fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`, bootloader `00324-PAKALA-1`, slot `_a`, and Android bootloader state `locked`
- captured fastboot state reports product `FroggerPro`, serial `00339362A001843`, `unlocked=no`, current slot `a`, slot count `2`, and `is-userspace=no`
- after the bootloader capture, the phone returned to Android with `sys.boot_completed=1`
- stock-state capture failures were limited to `proc-cmdline`, `display-modes-drm`, and `proc-device-tree-ls`, matching the stock user-build access limits already seen on this device family
- unlock / source-kernel attempt on 2026-04-28: `fastboot flashing unlock`, `fastboot flashing unlock_critical`, and `fastboot --force flashing unlock` all returned `OKAY`, while `fastboot getvar unlocked` still reported `no`; `fastboot flashing get_unlock_ability` reported `1`; a non-persistent `fastboot boot` of `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-stockcert-clean-001/boot.img` was therefore rejected with `Fastboot boot command is not available in locked device`; the phone returned to stock Android with `sys.boot_completed=1`
- second unlock attempt on 2026-04-28: the operator selected **Unlock the bootloader** on the device confirmation screen; after post-wipe setup and USB debugging re-enable, Android reported `ro.boot.vbmeta.device_state=unlocked`, `ro.boot.verifiedbootstate=orange`, and `ro.boot.flash.locked=0`
- post-unlock Android capture: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T214429Z/`
- first Clear source-kernel probe on 2026-04-28: non-persistent `fastboot boot` of `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-stockcert-clean-001/boot.img` (`sha256=f609233de0d7c32b3814abac80463e3451b778760f072c79a97c688112d2510d`) returned to Android; runner bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T214447Z-clear-unit3-stockcert-clean-001/`
- probe evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T214522Z/`; `/proc/version` showed `kleaf@expose-stockcert-clean`, `sys_boot_completed=1`, verified boot remained `orange`, `ro.boot.flash.locked=0`, slot remained `_a`, and the stock build fingerprint remained `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- pre-probe bootloader bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T214447Z-pre-clear-unit3-stockcert-clean-001-fastboot/`; post-probe bootloader bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T214530Z-post-clear-unit3-stockcert-clean-001-fastboot/`; both report product `FroggerPro`, serial `00339362A001843`, `unlocked=yes`, current slot `a`, slot count `2`, and `is-userspace=no`
- Clear 30-second stage0 control-plane probe on 2026-04-28: non-persistent `fastboot boot` of `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-control-plane-001-silver/boot.img` (`sha256=5c5e98ce9d1edd97ee4a27b23c47110a44cad9f5a4b56c8252d68635c42cd765`) returned to Android; runner bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T215233Z-clear-unit3-stage0-control-plane-030-001/`
- control-plane evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T215347Z/`; `/proc/version` showed `kleaf@expose-stage0-control-030`; logcat retained `350` `EXPOSE-BUILTIN-NATIVE-INIT` lines; one-pass module loading reported `requested_per_pass=120 loaded=120 existed=0 failed=0 skipped=0`; storage reached `by_name=115` at poll tick `1`; `/dev/block/by-name/metadata` mounted read-only at `/expose-metadata` and `/expose-control-metadata`; control ticks `0` through `30` held `by_name=115`, `metadata_entries=11`, and `tmp_entries=0`; stock handoff logged `event=handoff target=/init argv_count=1`
- control-plane pre-probe bootloader bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T215233Z-pre-clear-unit3-stage0-control-plane-030-001-fastboot/`; post-probe bootloader bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T215352Z-post-clear-unit3-stage0-control-plane-030-001-fastboot/`; both report product `FroggerPro`, serial `00339362A001843`, `unlocked=yes`, current slot `a`, slot count `2`, and `is-userspace=no`
- Clear deterministic stage0 payload probe on 2026-04-28: non-persistent `fastboot boot` of `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-payload-010-001-clear/boot.img` (`sha256=d03e88b65f50b4f03bcc0f7f34d7f9f39e7846bbef23662bb14aab162c0a89e6`, built from clean repo commit `fbbf967f8002c71af6da15be4806ec7e51ee9e4a`) returned to Android; runner bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T220320Z-clear-unit3-stage0-payload-010-001/`
- payload evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T220406Z/`; `/proc/version` showed `kleaf@expose-stage0-payload-010`; logcat retained `318` native init lines and `36` `EXPOSE-STAGE0-PAYLOAD` lines; `/expose-tool` ran `/expose-rc`, read `/proc/version`, listed `/dev/block/by-name` and `/expose-control-metadata`, read `super` metadata geometry and `misc`, wrote seven files under `/tmp/expose-control`, exited with status `0`, and stock handoff logged `event=handoff target=/init argv_count=1`
- payload pre-probe bootloader bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T220320Z-pre-clear-unit3-stage0-payload-010-001-fastboot/`; post-probe bootloader bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T220414Z-post-clear-unit3-stage0-payload-010-001-fastboot/`; both report product `FroggerPro`, serial `00339362A001843`, `unlocked=yes`, current slot `a`, slot count `2`, and `is-userspace=no`
- keep the clear case on while using **Clear** as its bench name; if the case comes off, add a different physical label before bench work
- when a persistent partition write on Clear is going to happen, capture the target partition, slot, input image SHA-256, stock restore image SHA-256, and host recovery route into the evidence bundle so the result is interpretable

### N-BLACK-CASE / Unit 4 (new intake)

Full identity from the retail-box photo recorded on 2026-08-21:

- **Retail name:** Nothing Phone (4a) Pro
- **Codename:** `FroggerPro` (`FroggerProEEA` product build)
- **Model:** `A069P`
- **Color:** Black
- **Bench identifier:** `N-BLACK-CASE` (clear case; keep the case with this unit)
- **RAM / ROM:** 8 GB / 128 GB
- **SKU:** `A10400333`
- **EAN / barcode:** `6974434228139`
- **Serial number:** `00333366J002730`
- **IMEI (1):** `356396152150621`
- **IMEI (2):** `356396152150639`
- **EID:** `89033023553429010000055122150498`
- **Manufacture date:** 2026-07-07
- **Lifecycle carbon footprint (as labeled):** 50.5 kg CO2e
- **Charger spec on box:** 2.5-50 W USB PD
- **Country of manufacture:** China

Intake completed on the Bones Mac mini on 2026-08-21 local time (2026-08-22
UTC):

- Current host: Bones Mac mini `100.106.94.95`, macOS USB location
  `0x02110000`, ADB path `usb:2-1.1`
- Stock-state bundle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260822T040216Z/`
- Stock identity: product build `FroggerProEEA`, device `FroggerPro`, platform
  `sun`, SoC `SM7750`, bootloader `00324-PAKALA-1`, slot `_a`
- Stock fingerprint:
  `Nothing/FroggerProEEA/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2604241447:user/release-keys`
- Locked-bootloader bundle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260822T040256Z-n-black-case-intake-locked/`
- Bootloader result: exact serial matched, product `FroggerPro`,
  `unlocked=no`, `secure=yes`, current slot `a`, slot count `2`,
  `is-userspace=no`, and `get_unlock_ability: 1`
- Developer Options and USB debugging enabled; automatic system updates
  disabled; wireless debugging off at final capture
- `hwid` and `pkhash` are not exposed as ordinary fastboot getvars on this
  firmware; the explicit unsupported responses are preserved in the bundle

Because it is the fleet's first 8 GB / 128 GB unit, do not reuse 12 GB / 256 GB
partition-layout assumptions, factory images, or restore sets until its layout
has been explicitly compared. Keep the clear case with this unit.

Rung-7b preparation and completion on 2026-08-23/24 UTC:

- Bootloader unlock evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260822T082303Z-n-black-case-unlocked/`;
  live fastboot reports serial `00333366J002730`, product `FroggerPro`,
  `unlocked=yes`, current slot `a`, `is-userspace=no`, and `boot_a` size
  `0x6000000`.
- Live Android returned on the same EEA build and reports stock kernel fragment
  `6.6.92-android15-8-g3637f4904cf5-ab13944661-4k`, slot `_a`, verified-boot
  state `orange`, and battery `100`.
- Exact published `2604241447` stock `boot.img` is staged on Bones as the
  `boot_a` restore image, size `100663296`, SHA-256
  `9fd6503e2e8fd464b76cb1ce890050be2d0f8dec725bca86fdf935dac484beb6`.
- Exact-build Expose candidate `rung7b-cold-boot-012.img`, size `100663296`,
  SHA-256
  `fb7c6b002649a22658185c19d21e22bb4b21b967b7cb3dcee961fa500e392377`,
  and the serial-pinned attended runner are staged under
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-black-case-7b/`.
  Read-only preflight passed in `bundles/20260823T104935Z-preflight`.
  Final attended nonpersistent validation in
  `bundles/20260823T234301Z-temporary-boot` recorded 367 accepted scroll
  events and 396 accepted atomic DRM submissions without an explicit failure,
  returned to fastboot after 339 seconds, and recovered the exact stock build.
- Candidates through 010 embedded an x86-64 Exact host and could not launch it
  on the phone. Candidate 011 instead pins the known-good N-BLACK rung-6
  static AArch64 host (`a601f3c4…a161925`) and static AArch64 payload tool
  (`a19562f8…216dd7a03`). It also omits the explicit ramoops command-line
  tuple that caused this exact release to reboot before replacement PID 1.
  Candidate 012 deterministically replaces the static host's pre-routing DONE
  branch with one AArch64 `nop`; its host SHA-256 is
  `481942b6…b0a262`, and the remaining pinned init/tool/payload inputs are
  unchanged from 011.
- The runner wrote candidate 012 to only `boot_a` in
  `bundles/20260823T234933Z-flash` and deliberately stopped in fastboot. The
  owner physically powered off, disconnected USB, pressed Power, and observed
  the Expose list on N-BLACK-CASE with no intervening host command. The bounded
  image returned to fastboot; `bundles/20260824T000636Z-restore` wrote only the
  exact stock `boot_a` and verified build `2604241447`, slot `a`, the full EEA
  stock fingerprint, and stock kernel. Stage 7b is complete. Full evidence is
  summarized in
  `docs/exact-drm-pixel-runs/20260823T234933Z-n-black-case-rung7b-untethered-cold-boot.md`.

### N-BLACK / Unit 5 (new intake)

Full identity from the retail-box photo recorded on 2026-08-21:

- **Retail name:** Nothing Phone (4a) Pro
- **Codename:** `FroggerPro`
- **Model:** `A069P`
- **Color:** Black
- **Bench identifier:** `N-BLACK` (uncased black unit)
- **RAM / ROM:** 12 GB / 256 GB
- **SKU:** `A10400338`
- **EAN / barcode:** `6974434228207`
- **Serial number:** `003383658003733`
- **IMEI (1):** `356396151439769`
- **IMEI (2):** `356396151439777`
- **EID:** `89033023553429010000055121302815`
- **Manufacture date:** 2026-05-12
- **Lifecycle carbon footprint (as labeled):** 50.5 kg CO2e
- **Charger spec on box:** 2.5-50 W USB PD
- **Country of manufacture:** China

Intake completed on the Bones Mac mini on 2026-08-21 local time (2026-08-22
UTC):

- Current host: Bones Mac mini `100.106.94.95`, macOS USB location
  `0x02120000`, ADB path `usb:2-1.2`
- Stock-state bundle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260822T040222Z/`
- Stock identity: product and device `FroggerPro`, platform `sun`, SoC
  `SM7750`, bootloader `00324-PAKALA-1`, slot `_a`
- Stock fingerprint:
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2603231635:user/release-keys`
- Locked-bootloader bundle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260822T040329Z-n-black-intake-locked/`
- Bootloader result: exact serial matched, product `FroggerPro`,
  `unlocked=no`, `secure=yes`, current slot `a`, slot count `2`,
  `is-userspace=no`, and `get_unlock_ability: 1`
- Developer Options and USB debugging enabled; automatic system updates
  disabled; wireless debugging off at final capture
- `hwid` and `pkhash` are not exposed as ordinary fastboot getvars on this
  firmware; the explicit unsupported responses are preserved in the bundle

Its capacity matches the established 12 GB / 256 GB fleet, but image
compatibility still requires explicit build and partition-layout checks; its
installed `2603231635` build differs from N-BLACK-CASE's EEA `2604241447`.

### N-BLACK / Unit 5 bootloader unlock (2026-08-23 UTC)

Charlie authorized the unlock for the rung-6 (fling physics) and rung-12
(on-screen keyboard) lane on N-BLACK, deliberately changing its risk tier from
deep reserve to experiment per the operational rules above. Evidence:

- Pre-unlock bundle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260823T015843Z-n-black-unlock/`
  (`unlocked=no`, product `FroggerPro`, slot `a`, battery 4413 mV)
- `fastboot flashing unlock` issued over the pinned Bones path; owner confirmed
  the device-side prompt physically. The wipe completed and the unit rebooted
  to stock post-wipe setup with USB debugging reset.
- Post-unlock bundle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260823T020543Z-post-nblack-unlock-fastboot/`
  (`unlocked=yes`, product `FroggerPro`, current slot `a`, `secure=yes`,
  battery 4419 mV).
- Post-wipe note: the stock build remains `2603231635`; ADB did not re-attach
  on macOS until USB debugging was re-enabled through setup, and the gadget's
  USB product-name suffix (`KERA-QRD_SN:<hex>`) is a per-boot instance id, not
  the phone serial — identity must be matched via the USB serial number or
  fastboot/adb serial, never the product name.

## Cellular SIM registry

Five T-Mobile US physical SIMs were purchased together and labeled `1` through
`5`. Their carrier-account PIN and per-SIM PUK codes are credentials and live
only in the private sidecar `$HOME/Dropbox/APIKeys/t-mobile.md`; do not copy
them into this repository. The cards all show an activation deadline of
2029-04-22.

| SIM label | Line | Assigned phone | Phone serial | Physical slot | State |
|---|---|---|---|---|---|
| `1` | `+1 650-468-1718` | `N-PINK` | `003163628001520` | SIM 1 | Installed; ADB verified `LOADED`, `T-Mobile`, MCC/MNC `310260` on 2026-08-22 |
| `2` | `+1 650-444-6497` | `N-SILVER` | `00339362A000940` | SIM 1 | Installed; ADB verified `LOADED`, T-Mobile `310260` in SIM 1 on LTE, with SIM 2 absent, on 2026-08-22 |
| `3` | `+1 650-841-2167` | `N-CLEAR` | `00339362A001843` | SIM 1 | Installed; ADB verified both slots `LOADED`, T-Mobile `310260` in SIM 1 and preserved Verizon `311480` in SIM 2, both on LTE, on 2026-08-22 |
| `4` | `+1 650-841-2168` | `N-BLACK-CASE` | `00333366J002730` | SIM 1 | Installed; ADB verified `LOADED`, T-Mobile `310260` in SIM 1 on LTE, with SIM 2 absent, on 2026-08-22 |
| `5` | `+1 650-841-2171` | `N-BLACK` | `003383658003733` | SIM 1 | Installed; ADB verified `LOADED`, T-Mobile `310260` in SIM 1 on LTE, with SIM 2 absent, on 2026-08-22 |

Treat the handwritten number on the SIM carrier as the allocation authority
until a live subscription reports a number. After installation, verify each
phone by serial-pinned ADB: SIM state must be `LOADED` in the intended slot and
the SIM operator must be `T-Mobile` / `310260`. Update `State` rather than
assuming that physical insertion proves the card-to-phone mapping.

## Operational rules

### On arrival of a new unit

1. Photograph the retail box label before unsealing.
2. Record the full identifier block in this LLP (model, color, SKU, SN, both IMEIs, EID if present, manufacture date, EAN).
3. Run `./scripts/collect-nothing-phone-device-info.sh` immediately after first `adb` handshake, before OEM unlock. Store the bundle in `~/expose-build/firmware/nothing-4a-pro/stock-state/<timestamp>/` and link its path from this LLP.
4. Run `./scripts/capture-nothing-phone-bootloader-state.sh` to capture locked-state `fastboot getvar all`, HWID, and PK hash. Link from this LLP.
5. Assign the unit a risk tier in the summary table.
6. Do not unlock the bootloader unless the tier assignment and rescue-path readiness justify it.

### When a unit bricks

1. Stop. Do not attempt random recovery.
2. Capture host-visible USB state (`lsusb`, Qualcomm `9008` presence, enumeration logs).
3. Record the failure sequence in a new Issue LLP, or in LLP 0113 if it is a repeat of the same recovery class, and update this LLP's unit status.
4. Rotate tiers deliberately. Under the accelerated posture, this may mean continuing with another Experiment unit while ordering or onboarding a replacement reserve.
5. Never let a brick silently consume the replacement reserve without updating this LLP.

### When ordering additional units

New Nothing Phone (4a) Pro orders should prefer:

- different colors from existing inventory, for visual differentiation
- the same `12 GB / 256 GB` SKU until there is a reason to vary, so the fleet is flash-compatible with one coherent stock image bundle
- the same region / carrier-neutral variant as existing units, for modem-firmware consistency

If a duplicate color arrives anyway, give it a stable bench identifier before
any experiment work. A case can serve as the identifier only while it stays with
that phone. If a larger SKU (e.g., 16 GB or higher storage) is chosen later,
note explicitly that partition layouts and factory-image bundles may differ.

## Cross-references

- **LLP 0122** — initial stock findings for this device family. This LLP inherits all device-class facts (SoC, GPU, panel, touch, partition layout, stock fingerprint) from there. That document is research-scoped and should not collect per-unit registry data.
- **LLP 0106** - the historical EDL unbrick plan for the original pink-unit brick. The original Hard Rule against blind `init_boot` flashes (now retired and replaced by evidence discipline per the 2026-04-28 acceleration posture) was a direct response to that incident.
- **LLP 0113** - the current pink-unit recovery field guide and the first successful path from Qualcomm `9008` back to Android/ADB.
- **LLP 0105** — the Pixel 10 Pro XL parallel bring-up plan. When this fleet is fully populated, the Pixel slot can return to its intended bounded-research role rather than being the only non-blocked hardware track.
- **LLP 0091** — reference-phone scope and three-bar hardware-reality classification. Fleet sizing should never distort that scope.
- **LLP 0104** — reference-phone exit criteria. Fleet redundancy is an operational precondition, not a product feature.

## Privacy note

The retail boxes recorded above contain SN, IMEI, and EID values for individual
units. Those are not secrets, but they are carrier-traceable hardware
identifiers and their usefulness outside the project is slightly higher than
zero.

If this repo ever moves toward public hosting:

- consider redacting SN and IMEI values here, or
- move them to a gitignored sidecar file (e.g., `roms-etc/device-identifiers.txt`, which is already covered by the `roms-etc/` gitignore entry) and leave only `<redacted>` placeholders in this LLP.

Until then, the full identifiers are recorded inline so they are usable from the repo without a second lookup.

## Open questions

1. Record the Silver / Unit 2 retail-box identifiers if that box label is still available.
2. Does Nothing's retail packaging reliably include the factory build fingerprint, or do we always have to boot the device once to capture it? If the latter, add a Phase -1 step to unit-arrival procedure.
3. Should the fleet eventually include a fourth "dissection" unit whose sole purpose is destructive physical inspection (serial / UART probing, test-point identification) rather than software experiments?
4. Why does Clear / Unit 3 report `get_unlock_ability: 1` but remain `unlocked: no` after successful-returning `fastboot flashing unlock` commands?
5. Should Clear / Unit 3 stay reserve-only now that its baseline is captured, or does the fleet deliberately accept three simultaneous experiment-capable units?
6. Decide whether N-BLACK-CASE and N-BLACK remain deep reserves on Bones or receive experiment roles after intake.
