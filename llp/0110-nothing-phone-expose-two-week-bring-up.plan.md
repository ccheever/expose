# LLP 0110: Nothing Phone Expose Two-Week Bring-Up Plan

**Type:** Plan
**Status:** Superseded
**Superseded by:** LLP 0120
**Systems:** Boot, Recovery, Device Support, Build, Operations
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-14
**Revised:** 2026-04-29
**Related:** LLP 0058, LLP 0091, LLP 0103, LLP 0104, LLP 0106, LLP 0107, LLP 0109, LLP 0111, LLP 0112, LLP 0113, LLP 0114, LLP 0120, LLP 0122, docs/phase0-getting-started.md

> **Status note (2026-04-29):** This two-week sprint plan has been substantially absorbed by **LLP 0120 (Fastest Path to D6 On-Device Shell)**, which broadens the scope to include Pixel and Pixel 10a hedges, an explicit display-path/evidence/control/storage gate structure, and the D6 demo contract. The historical content below is preserved for traceability; new sprint work runs against LLP 0120.

## Summary

This plan defines the next **two weeks** of concrete work for getting Expose moving forward on the Nothing Phone (4a) Pro (`FroggerPro` / `A069P`).

The key decision is:

> **The next schedule-driving milestone is not "install BusyBox." It is "own a reversible, observable early-boot path."**

BusyBox is still useful, but on this device it is only meaningful if it sits inside a boot path we can control, observe, and recover from. A shell that exists only as a convenience inside stock Android is nice for experiments; it is not the Expose bring-up milestone that unlocks the rest of the OS.

This plan therefore focuses on:

- a reproducible host-side probe-image pipeline
- evidence-rich, reversible boot experiments
- strong recovery discipline
- a clear handoff into the next phase: minimal Linux userspace, then compositor and platform work

## Current starting point

As of 2026-04-27, the repo knows the following:

- the pink unit was recovered from Qualcomm `9008` to stock Android / authorized `adb` per LLP 0113
- all three Nothing units (pink, silver, Clear) are experiment-capable per the 2026-04-28 LLP 0107 acceleration posture; no unit is sheltered as a permanent reserve
- the staged Windows `NothingFlashTool` + `25111Pro` path has now been validated in read-only mode on the silver unit per LLP 0109 and in recovery/write mode on the pink unit per LLP 0113
- the Nothing boot layout is split across `boot`, `init_boot`, `vendor_boot`, `dtbo`, and `vbmeta*` per LLP 0122
- temporary `boot.img` probes can influence kernel / cmdline, but the real generic ramdisk path on this device lives in `init_boot`
- a bad persistent `init_boot` write can push the phone into Qualcomm `9008` EDL and remove ordinary recovery surfaces

That means the project is no longer blocked on "do we have any plausible rescue path at all?" The repo now has a documented path back from `9008`, but persistent early-boot writes still require deliberate experiment approval and evidence capture.

## Goal

At the end of this two-week plan, the project should have:

1. a reproducible host-side pipeline for building probe kernels, initramfs images, and boot artifacts
2. a standard evidence bundle for every Nothing probe run
3. at least one **reversible, evidence-rich** probe path that can be repeated intentionally
4. a clear go / no-go decision on the next milestone after this plan:
   - either a safe temporary boot path is good enough to begin minimal Linux userspace work
   - or the project still needs a dedicated Experiment-tier unit before it can proceed

This is a Bar A / supportability foundation step. It is not yet a daily-driver step.

## Non-goals

This plan does **not** aim to deliver:

- telephony
- camera bring-up
- a real Expose compositor
- daily-driver usability

Those matter, but they are not the next bottleneck.

## Milestone ladder

This plan uses the following milestone ladder:

### M0: Host reproducibility

The host can rebuild the same probe artifacts on demand, with explicit inputs and outputs.

### M1: Reversible evidence-rich probe

A temporary probe boot produces meaningful evidence:

- cmdline change
- `kmsg` breadcrumbs
- `pstore` / crash evidence
- or other explicit proof the probe ran

and the phone returns cleanly to stock afterward.

### M2: Controlled first-stage hook

A custom early-userspace hook runs before stock Android and either:

- hands off cleanly to stock Android, or
- stays alive in a minimal shell / rescue surface

Under the 2026-04-28 LLP 0107 posture, this is now allowed on any Nothing unit; phone identity is no longer the gate.

### M3: Minimal Linux substrate

The phone can boot a minimal Linux userspace with persistence and network reachability.

This two-week plan is intended to complete **M0** and **M1**, and to prepare **M2** without forcing it unsafely.

## Operating rules for this plan

### 1. Respect fleet roles

Per LLP 0107 (2026-04-28 acceleration posture):

- all three Nothing units are experiment-capable; no unit is sheltered as a permanent reserve
- pink, silver, and Clear are all candidates for persistent boot-chain work when an experiment requires it
- evidence discipline (baselines + write-set record) applies to every persistent partition write, regardless of which phone

### 2. Favor temporary boots over persistent writes

If a probe can be expressed as:

- `fastboot boot`
- stock-kernel probe image
- non-persistent cmdline change
- host-side artifact comparison

prefer that over any persistent partition write.

### 3. Every probe must produce evidence

No more "black screen, maybe it ran" experiments if avoidable.

A valid probe must leave behind at least one of:

- explicit `kmsg` breadcrumbs
- `pstore` / `ramoops`
- Android-side post-boot evidence showing the probe affected cmdline / boot behavior
- a preserved host transcript

### 4. Keep recovery in the loop

LLP 0103 is not a later polish step. For this plan, "supportability" means:

- preserve stock artifacts
- preserve per-probe evidence bundles
- do not use a workflow that cannot be repeated or explained

## Workstreams

## A. Host pipeline and artifact discipline

This work happens first because it reduces risk everywhere else.

Target outputs:

- audited usage of the existing scripts:
  - `scripts/build-phase0-kernel.sh`
  - `scripts/build-phase0-initramfs.sh`
  - `scripts/build-phase0-stock-kernel-probe-image.sh`
  - `scripts/build-phase0-init-boot-probe-image.sh`
  - `scripts/build-nothing-phone-boot-image.sh`
  - `scripts/fastboot-boot-phase0.sh`
  - `scripts/collect-nothing-phone-device-info.sh`
  - `scripts/extract-nothing-phone-firmware.sh`
- a documented output directory layout for probe artifacts and evidence bundles
- a repeatable "build -> stage -> boot -> collect evidence" operator flow

Specific tasks:

1. Audit which scripts are still current versus stale assumptions from before LLP 0122 / LLP 0106 / LLP 0109.
2. Normalize output paths under one Nothing-specific build root.
3. Define a standard probe transcript bundle that captures:
   - built artifacts
   - input hashes
   - commands run
   - host output
   - post-boot evidence
4. Make sure every temporary probe image can be regenerated from versioned repo state plus archived stock inputs.

## B. Observability-first probe design

The probe payload should optimize for evidence, not heroics.

Desired probe characteristics:

- minimal delta from stock
- explicit breadcrumbs very early in boot
- no dependence on a serial console being present
- easy comparison against stock after reboot

Priority evidence channels on this device:

- effective kernel cmdline as seen from Android after a successful return to stock
- `kmsg` breadcrumbs that survive long enough to be captured
- `pstore` / `ramoops` if the probe crashes or triggers a panic path
- saved host-side transcript from `fastboot boot`

Concrete design goal:

- standardize one "evidence probe" image whose whole job is to prove that Expose-controlled code or cmdline ran, not to become a full system yet

## C. Reversible probe execution on hardware

This workstream is about *probe quality*, not phone identity. Reversible probes are still preferred when they answer the question; persistent writes are in scope when they don't.

Default path for any Nothing unit:

- stock capture refresh if needed
- temporary boot image probe
- explicit evidence capture
- clean return to stock

Persistent-write path (any Nothing unit, when the question genuinely requires persistence):

- documented write scope: target partition, slot, input image SHA-256, stock restore image SHA-256, named recovery route
- prefer flash/restore drills over one-way writes when the post-write state doesn't need to persist
- accept that an `init_boot` brick is recoverable (LLP 0113) rather than project-ending

Success condition for this workstream:

- one reversible Nothing probe can be run deliberately and repeated without improvisation

## D. Early-userspace shell preparation

This is where BusyBox still matters, but only as a servant of the real milestone.

The correct role for BusyBox in this plan:

- provide the contents of a minimal initramfs / rescue shell
- help with very early filesystem, logging, and handoff experiments
- act as a debugging surface if and when M2 becomes safe

The wrong role for BusyBox in this plan:

- becoming the goal by itself
- triggering persistent writes that don't actually require persistence to answer the question

Preparatory tasks that are safe now:

1. Make the BusyBox-based initramfs build reproducible.
2. Define the init script shape for:
   - breadcrumb logging
   - optional pause / shell mode
   - safe handoff back to stock
3. Keep this payload ready for any persistent-write window across the fleet, with the LLP 0107 evidence-discipline checklist captured for whichever unit is used.

## Two-week schedule

## Week 1: Reproducibility and evidence

### Day 1-2: script and artifact audit

- audit existing Nothing phase-0 scripts against current LLP knowledge
- document which scripts are:
  - current
  - current but missing observability
  - stale / unsafe / misleading
- freeze the stock inputs and extracted boot artifacts the scripts depend on

### Day 3-4: evidence bundle design

- define a standard Nothing probe evidence bundle
- ensure the host captures:
  - command transcript
  - built image hashes
  - stock artifact references
  - post-probe `adb` evidence when the device returns

### Day 5: dry-run the host pipeline end to end

- no risky device step required yet
- prove that the host can rebuild the intended probe artifacts cleanly from repo state

**Week 1 exit bar:**

- M0 completed
- one documented operator flow exists for building and staging a Nothing probe

## Week 2: reversible probe execution

### Day 6-7: finalize one evidence-rich temporary probe

- choose the narrowest temporary probe path
- bias toward stock-kernel / cmdline influence and observable breadcrumbs
- prefer a probe that can succeed even if custom early userspace is not yet active

### Day 8-9: run the reversible probe on hardware

- run the chosen probe on whichever Nothing unit is available; phone identity no longer dictates probe scope
- capture evidence and return cleanly to stock
- if the probe fails silently, stop and improve observability before trying again

### Day 10: evaluate next gate

Decide which of the following is now true:

1. **Advance to minimal Linux substrate work.**
   A temporary probe path is now reliable enough that the project can begin building toward the Step 2 userspace target from LLP 0058.
2. **Blocked on experiment hardware.**
   The remaining work requires a true Experiment-tier unit or a fully closed rescue loop before it is responsible to continue.
3. **Blocked on observability.**
   The probe path is still too blind, so the next plan must focus on evidence channels before attempting richer bring-up.

**Week 2 exit bar:**

- M1 completed, or
- a clear and justified block recorded instead of ambiguous "kind of maybe progress"

## Exit criteria

This two-week plan counts as a success if the repo ends up with:

- one short-horizon bring-up plan that matches the current Nothing reality
- one reproducible host-side probe pipeline
- one standard Nothing probe evidence bundle format
- one reversible, evidence-rich probe result, or a clearly justified block
- an explicit next-step decision between:
  - minimal Linux userspace
  - experiment-only early-userspace work
  - observability-first follow-up

## Failure conditions

This plan should be treated as failed if:

- it produces new ambiguous probes with weak evidence
- a persistent write happens without the LLP 0107 evidence-discipline checklist captured, leaving the post-write state uninterpretable
- it expands into telephony / camera / compositor work without clearing the boot and supportability groundwork

## Immediate checklist

If starting this plan right now:

1. Audit the Nothing build / boot / evidence scripts.
2. Define the canonical artifact and evidence directories.
3. Standardize one evidence-first temporary probe image.
4. Run reversible probe work on whichever Nothing unit is available; capture the LLP 0107 evidence checklist if the work crosses into a persistent write.
5. At the end of the first successful reversible probe, explicitly decide whether the next milestone is:
   - minimal Linux userspace, or
   - early-userspace work backed by the LLP 0107 evidence discipline

This is the shortest honest path from today's state toward actually building Expose on the Nothing Phone.
