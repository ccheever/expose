# LLP 0107: Nothing Phone (4a) Pro Device Fleet

**Type:** Issue
**Status:** Active
**Systems:** Hardware, Device Support, Operations
**Author:** Charlie Cheever / Claude Opus 4.6
**Date:** 2026-04-12
**Revised:** 2026-04-14
**Related:** LLP 0091, LLP 0099, LLP 0103, LLP 0104, LLP 0105, LLP 0106, LLP 0109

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
- **color-differentiated** so operators can identify units visually at a glance without reading serial numbers off the back of each phone

Three units is the minimum useful number:

- 1 working unit under active experimentation (acceptable to brick)
- 1 reserve / known-good unit (must not be risked until the primary brick recovers)
- 1 deep reserve (absorbs the case where both an experiment and the recovery go wrong)

Two is too few: the moment the experimental unit bricks, the reserve is immediately consumed and there is no longer any redundancy. One is the current state, and LLP 0106 is the result.

### Risk policy

At any given time, each unit has exactly one **risk tier**:

| Tier | Meaning | Allowed operations |
|---|---|---|
| **Experiment** | This unit is expected to take persistent-flash risk. | All reversible probes; persistent `init_boot` / `boot` / `vendor_boot` flashes allowed once the rescue path from LLP 0106 has been proven end-to-end on *some other* unit. |
| **Known-good reserve** | This unit must remain bootable. | Stock capture, unlock, temporary `fastboot boot` probes only. No persistent partition writes outside stock restore. |
| **Deep reserve** | Sealed or minimally touched. | Unboxing, OEM unlock, first `adb` handshake. Ideally held at stock for as long as possible. |

Exactly one unit occupies each tier at a time. When the Experiment unit bricks or is restored, tiers rotate deliberately, not by accident. Rotations are recorded in this document.

### Hard rule

**No persistent `init_boot` flash on any unit until the LLP 0106 rescue path has been successfully exercised on at least one other unit and the `dangerous`-gated flash flow from LLP 0106 Phase 6 is in place.**

This is the single most important rule in this document. It is the direct operational consequence of the incident recorded in LLP 0106.

## Unit registry

### Summary table

| Label | Color | Model | Capacity | SKU | Manufacture date | Tier | Status |
|---|---|---|---|---|---|---|---|
| **Pink** | Pink | A069P | 12 GB / 256 GB | A10400316 | 2026-02-10 | **Bricked** | **EDL-bricked per LLP 0106; recovery in progress** |
| **Silver** | Silver | A069P | TBD | TBD | TBD | **Known-good reserve** | **Present and stable after reversible boot probes and read-only Windows EDL validation per LLP 0109** |
| **Unit 3** | TBD | A069P | TBD | TBD | TBD | Deep reserve (on arrival) | Ordered 2026-04-12, not yet delivered |

**Current fleet state (2026-04-14):** there is now one working unit and one bricked unit. The silver unit is the active Known-good reserve and must stay on the reversible-only side of the risk policy. The pink unit remains in Qualcomm `9008` EDL under LLP 0106. This improves schedule safety, but it does not lift the hard rule against persistent `init_boot` flashes: the rescue path still has not been proven end to end on a different unit.

### Pink unit (current primary)

Full identity from the retail box:

- **Retail name:** Nothing Phone (4a) Pro
- **Codename:** `FroggerPro` (per LLP 0099)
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

SoC and bootloader identity are inherited from LLP 0099 because this device is part of the same `FroggerPro` / `SM7750` family:

- SoC: Qualcomm `SM7750` (`sun` board)
- GPU: Adreno (open Vulkan via Mesa Turnip per LLP 0091)
- Stock boot chain: separate `boot`, `init_boot`, `vendor_boot`, `dtbo`, `vbmeta*` partitions per LLP 0099 and LLP 0066
- Pre-brick stock build fingerprint (from LLP 0099): `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`

**Per-unit bootloader identifiers** (confirmed to belong to this pink unit, previously captured in LLP 0106):

- HWID: `002d80e101cf0000`
- PK hash prefix: `3118d4be87c9eea4`
- Pre-brick active slot: `a`
- Pre-brick bootloader state: `unlocked: yes`

These are the identifiers that an EDL recovery programmer must match. They are pinned here in addition to LLP 0106 because LLP 0107 is the canonical per-unit registry and LLP 0106 is scoped to a single recovery incident.

**Current status (confirmed 2026-04-12):** this is the unit documented as EDL-bricked in LLP 0106. The incident timeline is:

1. **2026-02-10** — manufactured (per box label)
2. **2026-04-10** — first stock capture recorded in LLP 0099; device was unlocked and booting normally
3. **Between 2026-04-10 and 2026-04-12** — a modified `init_boot` image was flashed; device fell out of Android and ordinary fastboot and landed in host-visible Qualcomm `05c6:9008` EDL / QDL mode
4. **2026-04-12** — LLP 0106 opened to define the recovery plan; `bkerler/edl` with a near-match Nothing programmer was rejected with Sahara error `0x29`

Recovery work on this unit is tracked in LLP 0106. This LLP should not duplicate that plan; it should only reflect the outcome (recovered / blocked / written off) once LLP 0106 closes.

### Silver unit (current reserve)

- Physically present by 2026-04-14 and attached to the Windows validation host
- Confirmed over `adb` as model `A069P` / device `FroggerPro`
- Confirmed on stock build family `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- Confirmed on active slot `_a` before the read-only EDL round-trip
- Completed the LLP 0109 read-only Windows validation using the staged `25111Pro` service package and returned to normal `adb`

Known missing registry data:

- retail box identifiers for this unit have not yet been copied into the repo
- capacity, SKU, serial number, IMEIs, and manufacture date still need to be recorded if this unit is going to remain in the long-term fleet registry

Operational rule for this unit:

- keep it in the Known-good reserve tier until LLP 0106 has a proven end-to-end rescue recipe on some other unit
- reversible `fastboot boot` style probes are acceptable
- no persistent partition writes outside stock restore

### Unit 3 (incoming)

- Third color, purchased as fleet redundancy on 2026-04-12
- Update this section on delivery with the full identifier block from the retail box
- Default role on arrival: **Deep reserve**
- Keep at stock for as long as plausible; only unlock and register it when the other two are both in use or one of them has bricked

## Operational rules

### On arrival of a new unit

1. Photograph the retail box label before unsealing.
2. Record the full identifier block in this LLP (model, color, SKU, SN, both IMEIs, manufacture date, EAN).
3. Run `./scripts/collect-nothing-phone-device-info.sh` immediately after first `adb` handshake, before OEM unlock. Store the bundle in `~/expose-build/firmware/nothing-4a-pro/stock-state/<timestamp>/` and link its path from this LLP.
4. Run `./scripts/capture-nothing-phone-bootloader-state.sh` to capture locked-state `fastboot getvar all`, HWID, and PK hash. Link from this LLP.
5. Assign the unit a risk tier in the summary table.
6. Do not unlock the bootloader unless the tier assignment and rescue-path readiness justify it.

### When a unit bricks

1. Stop. Do not attempt random recovery.
2. Capture host-visible USB state (`lsusb`, Qualcomm `9008` presence, enumeration logs).
3. Record the failure sequence in LLP 0106 (or a new Issue LLP if a second incident occurs) and update this LLP's unit status.
4. Rotate tiers: the previous Known-good reserve becomes the new Experiment unit only once the brick recovery path has been re-validated or explicitly accepted as blocked.
5. Never let a brick silently promote the Deep reserve into the working unit without going through this checklist.

### When ordering additional units

New Nothing Phone (4a) Pro orders should prefer:

- different colors from existing inventory, for visual differentiation
- the same `12 GB / 256 GB` SKU until there is a reason to vary, so the fleet is flash-compatible with one coherent stock image bundle
- the same region / carrier-neutral variant as existing units, for modem-firmware consistency

If a larger SKU (e.g., 16 GB or higher storage) is chosen later, note explicitly that partition layouts and factory-image bundles may differ.

## Cross-references

- **LLP 0099** — initial stock findings for this device family. This LLP inherits all device-class facts (SoC, GPU, panel, touch, partition layout, stock fingerprint) from there. That document is research-scoped and should not collect per-unit registry data.
- **LLP 0106** — the EDL unbrick plan for the currently bricked `FroggerPro` unit. This LLP's Hard Rule exists because of the incident documented there.
- **LLP 0105** — the Pixel 10 Pro XL parallel bring-up plan. When this fleet is fully populated, the Pixel slot can return to its intended bounded-research role rather than being the only non-blocked hardware track.
- **LLP 0091** — reference-phone scope and three-bar hardware-reality classification. Fleet sizing should never distort that scope.
- **LLP 0104** — reference-phone exit criteria. Fleet redundancy is an operational precondition, not a product feature.

## Privacy note

The retail box recorded above contains the SN and both IMEIs for the pink unit. Those are not secrets, but they are carrier-traceable hardware identifiers and their usefulness outside the project is slightly higher than zero.

If this repo ever moves toward public hosting:

- consider redacting SN and IMEI values here, or
- move them to a gitignored sidecar file (e.g., `roms-etc/device-identifiers.txt`, which is already covered by the `roms-etc/` gitignore entry) and leave only `<redacted>` placeholders in this LLP.

Until then, the full identifiers are recorded inline so they are usable from the repo without a second lookup.

## Open questions

1. Which colors are Unit 2 and Unit 3? Update the registry on delivery.
2. Does Nothing's retail packaging reliably include the factory build fingerprint, or do we always have to boot the device once to capture it? If the latter, add a Phase -1 step to unit-arrival procedure.
3. Should the fleet eventually include a fourth "dissection" unit whose sole purpose is destructive physical inspection (serial / UART probing, test-point identification) rather than software experiments?
4. If the pink unit is not recoverable through LLP 0106 and has to be written off, does Unit 2 inherit the Experiment tier or does the fleet stay at "no Experiment unit" until Unit 3 also arrives, to preserve redundancy from the start?
